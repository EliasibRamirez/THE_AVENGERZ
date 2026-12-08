/** Leaflet interaction for an axis-aligned analysis rectangle. Bounds: W, S, E, N. */
const CDN = "https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist";
const DRAFT_KEY = "the-avengerz-area-draft";
const mountedEditors = new WeakMap();
const clamp = (value, min, max) => Math.max(min, Math.min(value, max));

export function readDraft(editId, storage) {
    try {
        const target = storage === undefined ? globalThis.sessionStorage : storage;
        const saved = JSON.parse(target.getItem(DRAFT_KEY) || "null");
        if (saved?.id !== editId || !Array.isArray(saved.bounds)
            || saved.bounds.length !== 4 || !saved.bounds.every(Number.isFinite)) return null;
        return saved;
    } catch {
        return null;
    }
}

export function writeDraft(value, storage) {
    try {
        const target = storage === undefined ? globalThis.sessionStorage : storage;
        if (value === null) target.removeItem(DRAFT_KEY);
        else target.setItem(DRAFT_KEY, JSON.stringify(value));
        return true;
    } catch {
        // El editor sigue funcionando en memoria si el navegador bloquea el almacenamiento.
        return false;
    }
}

export function moveArea(bounds, domain, dx, dy) {
    const x = clamp(dx, domain[0] - bounds[0], domain[2] - bounds[2]);
    const y = clamp(dy, domain[1] - bounds[1], domain[3] - bounds[3]);
    return [Math.max(domain[0], bounds[0] + x), Math.max(domain[1], bounds[1] + y),
            Math.min(domain[2], bounds[2] + x), Math.min(domain[3], bounds[3] + y)];
}

export function resizeArea(bounds, domain, step, handle, lon, lat) {
    const [w, s, e, n] = bounds;
    return [
        handle.includes("w") ? clamp(lon, domain[0], e - step[0]) : w,
        handle.includes("s") ? clamp(lat, domain[1], n - step[1]) : s,
        handle.includes("e") ? clamp(lon, w + step[0], domain[2]) : e,
        handle.includes("n") ? clamp(lat, s + step[1], domain[3]) : n,
    ];
}

function leafletBounds([w, s, e, n]) {
    return [[s, w], [n, e]];
}

function handlePositions([w, s, e, n]) {
    const y = (s + n) / 2;
    const x = (w + e) / 2;
    return {nw: [n, w], n: [n, x], ne: [n, e], e: [y, e],
            se: [s, e], s: [s, x], sw: [s, w], w: [y, w], center: [y, x]};
}

function drawEditor(L, element, data, saveDraft, apply) {
    const map = L.map(element, {zoomSnap: 0.25, minZoom: 4, maxZoom: 17});
    const initialViewport = leafletBounds(data.domain);
    if (data.view) {
        map.setView(data.view.center, data.view.zoom);
    } else {
        map.fitBounds(initialViewport, {padding: [25, 25]});
    }
    const tiles = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}";
    const attribution = "Esri, HERE, Garmin, USGS, NGA, OpenStreetMap contributors and the GIS User Community";
    element.classList.toggle("av-editor-dark", !data.topographic);
    L.tileLayer(tiles, {attribution}).addTo(map);
    L.geoJSON(data.geometry, {interactive: false, style: {
        color: "#6796a9", weight: 1, opacity: 0.55, fillOpacity: 0,
    }}).addTo(map);
    L.circleMarker(data.position, {
        interactive: false, color: "#503e14", fillColor: "#ffe08a", fillOpacity: 1, radius: 6,
    }).addTo(map);

    let area = data.bounds;
    const rectangle = L.rectangle(leafletBounds(area), {
        color: "#8df5ce", weight: 2.5, fillColor: "#58dabb", fillOpacity: 0.18,
        className: "av-selection-rectangle",
    }).addTo(map);
    const handles = {};
    for (const [name, point] of Object.entries(handlePositions(area))) {
        const center = name === "center";
        const icon = L.divIcon({
            className: `av-area-handle av-area-${name}`, iconSize: center ? [24, 24] : [15, 15],
            html: center ? "✥" : "",
        });
        handles[name] = L.marker(point, {
            icon, draggable: true, zIndexOffset: 100, keyboard: false,
            title: center ? "Mover área" : "Redimensionar área",
        }).addTo(map);
    }

    const update = (bounds, activeHandle) => {
        area = bounds;
        rectangle.setBounds(leafletBounds(area));
        for (const [name, point] of Object.entries(handlePositions(area))) {
            if (name !== activeHandle) handles[name].setLatLng(point);
        }
    };
    const persist = () => {
        const center = map.getCenter();
        saveDraft({bounds: area, view: {center: [center.lat, center.lng], zoom: map.getZoom()}});
    };

    for (const [name, handle] of Object.entries(handles)) {
        let start;
        handle.on("dragstart", () => { start = [...area]; });
        handle.on("drag", () => {
            const point = handle.getLatLng();
            if (name === "center") {
                const [lat, lon] = handlePositions(start).center;
                update(moveArea(start, data.domain, point.lng - lon, point.lat - lat), name);
            } else {
                update(resizeArea(start, data.domain, data.step, name, point.lng, point.lat), name);
            }
        });
        handle.on("dragend", () => { update(area); persist(); });
    }

    let drag = null;
    rectangle.on("mousedown", (event) => {
        if (event.originalEvent.button !== 0) return;
        L.DomEvent.stopPropagation(event.originalEvent);
        drag = {area: [...area], point: event.latlng};
        map.dragging.disable();
    });
    map.on("mousemove", (event) => {
        if (!drag) return;
        update(moveArea(drag.area, data.domain, event.latlng.lng - drag.point.lng, event.latlng.lat - drag.point.lat));
    });
    const endDrag = () => {
        if (!drag) return;
        drag = null;
        map.dragging.enable();
        persist();
    };
    window.addEventListener("mouseup", endDrag);
    const observer = new ResizeObserver(() => map.invalidateSize({pan: false}));
    observer.observe(element);
    return {
        confirm: () => apply(area),
        cleanup: () => {
            observer.disconnect();
            window.removeEventListener("mouseup", endDrag);
            map.remove();
        },
    };
}

export default function render({parentElement, data, setTriggerValue}) {
    const element = parentElement.querySelector(".av-editor-map");
    mountedEditors.get(element)?.();
    const button = parentElement.querySelector(".av-editor-apply");
    const status = parentElement.querySelector(".av-editor-status");
    button.disabled = true;
    const stylesheet = document.createElement("link");
    stylesheet.rel = "stylesheet";
    stylesheet.href = CDN + "/leaflet.css";
    parentElement.appendChild(stylesheet);

    let editor;
    let closed = false;
    const draft = readDraft(data.edit_id);
    const cleanup = () => {
        if (closed) return;
        closed = true;
        stylesheet.remove();
        button.onclick = null;
        if (editor) editor.cleanup();
        mountedEditors.delete(element);
    };
    mountedEditors.set(element, cleanup);
    import(CDN + "/leaflet-src.esm.js").then((L) => {
        if (closed) return;
        editor = drawEditor(L, element, {...data, ...draft}, (next) => {
            writeDraft({id: data.edit_id, ...next});
        }, (bounds) => {
            writeDraft(null);
            setTriggerValue("apply", bounds);
        });
        button.onclick = editor.confirm;
        button.disabled = false;
        status.textContent = "Arrastra el rectángulo o la cruz para moverlo. Usa los ocho tiradores para cambiar su tamaño.";
    }).catch((error) => {
        console.error("THE AVENGERZ: error al cargar el editor de área", error);
        if (!closed) status.textContent = "No se pudo cargar el editor cartográfico. Cancela y vuelve a intentar.";
    });
    return cleanup;
}
