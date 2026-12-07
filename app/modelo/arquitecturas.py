"""Redes A22. La grilla y la topografía se reciben como buffers."""

import torch
from torch import nn
from torch.nn import functional as F


def clip_physical(p):
    return torch.cat([p[..., :1].clamp(0, 100), p[..., 1:]], dim=-1)


class Res(nn.Module):
    def __init__(self, w):
        super().__init__()
        self.net = nn.Sequential(
            nn.GroupNorm(8, w), nn.SiLU(), nn.Conv2d(w, w, 3, padding=1),
            nn.GroupNorm(8, w), nn.SiLU(), nn.Conv2d(w, w, 3, padding=1)
        )
    def forward(self, x):
        return x + 0.5 * self.net(x)


class GeoUNet(nn.Module):
    def __init__(self, s, grid, geo, w=32):
        super().__init__()
        self.register_buffer("grid", torch.as_tensor(grid)[None])
        self.register_buffer("geo", torch.as_tensor(geo)[None])
        for k in ["cy", "cx", "slope", "scale", "clim_feat"]:
            self.register_buffer(k, torch.as_tensor(s[k]))
        self.encoder = nn.Sequential(nn.Conv2d(34, w, 3, padding=1), Res(w), Res(w))
        self.fuse = nn.Conv2d(w + geo.shape[0] + 8, w, 3, padding=1)
        self.e1 = nn.Sequential(Res(w), Res(w))
        self.d1 = nn.Conv2d(w, 2*w, 3, stride=2, padding=1)
        self.e2 = nn.Sequential(Res(2*w), Res(2*w))
        self.d2 = nn.Conv2d(2*w, 3*w, 3, stride=2, padding=1)
        self.mid = nn.Sequential(Res(3*w), nn.Dropout2d(0.08), Res(3*w))
        self.u2 = nn.Sequential(nn.Conv2d(5*w, 2*w, 1), Res(2*w), Res(2*w))
        self.u1 = nn.Sequential(nn.Conv2d(3*w, w, 1), Res(w), Res(w))
        self.head = nn.ModuleList([
            nn.Sequential(nn.Conv2d(w, 16, 3, padding=1), nn.SiLU(), nn.Conv2d(16, 1, 1))
            for _ in range(4)
        ])
        for head in self.head:
            nn.init.zeros_(head[-1].weight)
            nn.init.zeros_(head[-1].bias)

    def mos(self, c, h):
        return self.cy[h] + torch.einsum("bhwi,hwij->bhwj", c-self.cx[h], self.slope).float()

    def forward(self, x, c, h):
        b = len(x)
        f = F.grid_sample(
            self.encoder(x).float(), self.grid.expand(b, -1, -1, -1),
            align_corners=True, padding_mode="border"
        )
        f = self.fuse(torch.cat([
            f, self.geo.expand(b, -1, -1, -1),
            self.clim_feat[h].permute(0, 3, 1, 2),
            ((self.mos(c, h) - self.cy[h]) / self.scale).permute(0, 3, 1, 2)
        ], dim=1))
        a = self.e1(f)
        b2 = self.e2(self.d1(a))
        z = self.mid(self.d2(b2))
        z = self.u2(torch.cat([
            F.interpolate(z, size=b2.shape[-2:], mode="bilinear", align_corners=False), b2
        ], dim=1))
        z = self.u1(torch.cat([
            F.interpolate(z, size=a.shape[-2:], mode="bilinear", align_corners=False), a
        ], dim=1))
        delta = torch.cat([head(z) for head in self.head], dim=1).permute(0, 2, 3, 1).float()
        return c + delta * self.scale


class SpectralConv2d(nn.Module):
    def __init__(self, width, modes_y, modes_x):
        super().__init__()
        self.my, self.mx = modes_y, modes_x
        shape = (width, width, modes_y, modes_x, 2)
        self.wp = nn.Parameter(torch.randn(shape) * (0.5 / width) ** 0.5)
        self.wn = nn.Parameter(torch.randn(shape) * (0.5 / width) ** 0.5)

    def forward(self, x):
        with torch.autocast(device_type=x.device.type, enabled=False):
            x = x.float()
            h, w = x.shape[-2:]
            assert 2*self.my <= h and self.mx <= w//2 + 1
            f = torch.fft.rfft2(x, norm="ortho")
            p = torch.view_as_complex(self.wp.contiguous())
            n = torch.view_as_complex(self.wn.contiguous())
            out = f.new_zeros((len(x), p.shape[1], h, w//2 + 1))
            out[:, :, :self.my, :self.mx] = torch.einsum(
                "bihw,iohw->bohw", f[:, :, :self.my, :self.mx], p
            )
            out[:, :, -self.my:, :self.mx] = torch.einsum(
                "bihw,iohw->bohw", f[:, :, -self.my:, :self.mx], n
            )
            return torch.fft.irfft2(out, s=(h, w), norm="ortho")


class FNOBlock(nn.Module):
    def __init__(self, w, modes_y, modes_x, pad=3):
        super().__init__()
        self.pad = pad
        self.norm = nn.GroupNorm(8, w)
        self.spectral = SpectralConv2d(w, modes_y, modes_x)
        self.local = nn.Conv2d(w, w, 3, padding=1)
        self.mix = nn.Sequential(nn.GELU(), nn.Conv2d(w, w, 1), nn.Dropout2d(0.05))

    def forward(self, x):
        z = self.norm(x)
        p = self.pad
        spec = self.spectral(F.pad(z, (p, p, p, p), mode="reflect"))[:, :, p:-p, p:-p]
        return x + 0.5 * self.mix(spec + self.local(z))


class GeoFNO(nn.Module):
    def __init__(self, s, grid, geo, w=32, mid=32):
        super().__init__()
        self.register_buffer("grid", torch.as_tensor(grid)[None])
        self.register_buffer("geo", torch.as_tensor(geo)[None])
        for k in ["cy", "cx", "slope", "scale", "clim_feat"]:
            self.register_buffer(k, torch.as_tensor(s[k]))
        self.encoder = nn.Sequential(
            nn.Conv2d(34, w, 3, padding=1),
            *[FNOBlock(w, 5, 5) for _ in range(3)]
        )
        self.fuse = nn.Conv2d(w + geo.shape[0] + 8, w, 3, padding=1)
        self.local = nn.Sequential(Res(w), Res(w))
        self.down = nn.Conv2d(w, mid, 3, stride=2, padding=1)
        self.middle = nn.Sequential(*[FNOBlock(mid, 8, 6) for _ in range(3)])
        self.up = nn.Sequential(
            nn.Conv2d(mid+w, w, 1), Res(w), nn.Dropout2d(0.08), Res(w)
        )
        self.head = nn.ModuleList([
            nn.Sequential(nn.Conv2d(w, 16, 3, padding=1), nn.SiLU(), nn.Conv2d(16, 1, 1))
            for _ in range(4)
        ])
        for head in self.head:
            nn.init.zeros_(head[-1].weight)
            nn.init.zeros_(head[-1].bias)

    def mos(self, c, h):
        return self.cy[h] + torch.einsum("bhwi,hwij->bhwj", c-self.cx[h], self.slope).float()

    def forward(self, x, c, h):
        b = len(x)
        f = F.grid_sample(
            self.encoder(x).float(), self.grid.expand(b, -1, -1, -1),
            align_corners=True, padding_mode="border"
        )
        f = self.fuse(torch.cat([
            f, self.geo.expand(b, -1, -1, -1),
            self.clim_feat[h].permute(0, 3, 1, 2),
            ((self.mos(c, h) - self.cy[h]) / self.scale).permute(0, 3, 1, 2)
        ], dim=1))
        local = self.local(f)
        z = self.middle(self.down(local))
        z = self.up(torch.cat([
            F.interpolate(z, size=local.shape[-2:], mode="bilinear", align_corners=False), local
        ], dim=1))
        delta = torch.cat([head(z) for head in self.head], dim=1).permute(0, 2, 3, 1).float()
        return c + delta * self.scale


class WindVectorHead(nn.Module):
    def __init__(self, w=32):
        super().__init__()
        self.pre = nn.Sequential(nn.GroupNorm(8, w), nn.SiLU(), nn.Conv2d(w, w, 1))
        self.branches = nn.ModuleList([
            nn.Sequential(
                nn.Conv2d(w, w, 3, padding=d, dilation=d, groups=w, bias=False),
                nn.Conv2d(w, w, 1, bias=False),
                nn.GroupNorm(8, w), nn.SiLU()
            ) for d in (1, 2, 4)
        ])
        self.fuse = nn.Sequential(
            nn.Conv2d(3*w, w, 1, bias=False), nn.GroupNorm(8, w), nn.SiLU()
        )
        self.refine = nn.Sequential(
            nn.Conv2d(w, w, 3, padding=1, groups=w, bias=False),
            nn.Conv2d(w, w, 1), nn.SiLU()
        )
        self.out = nn.Conv2d(w, 2, 1)
        nn.init.zeros_(self.out.weight)
        nn.init.zeros_(self.out.bias)

    def forward(self, z):
        a = self.pre(z)
        b = self.fuse(torch.cat([branch(a) for branch in self.branches], dim=1))
        r = z + b
        return self.out(r + 0.5 * self.refine(r))


class GeoUNetWind(GeoUNet):
    def __init__(self, s, grid, geo, w=32):
        super().__init__(s, grid, geo, w=w)
        self.head = nn.ModuleList([self.head[0], self.head[1], WindVectorHead(w)])


class GeoFNOWind(GeoFNO):
    def __init__(self, s, grid, geo, w=32, mid=32):
        super().__init__(s, grid, geo, w=w, mid=mid)
        self.head = nn.ModuleList([self.head[0], self.head[1], WindVectorHead(w)])


def make_model(s, grid, geo, branch, arch):
    if branch == "core":
        model = GeoUNet(s, grid, geo) if arch == "UNet" else GeoFNO(s, grid, geo)
    elif branch == "wind":
        model = GeoUNetWind(s, grid, geo) if arch == "UNet" else GeoFNOWind(s, grid, geo)
    else:
        raise ValueError(branch)
    # A17 duplicaba el dropout de la base. Se aplica a ambas ramas A22.
    for module in model.modules():
        if isinstance(module, nn.Dropout2d):
            module.p = min(0.50, 2.0 * module.p)
    return model
