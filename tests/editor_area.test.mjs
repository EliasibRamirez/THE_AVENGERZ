import assert from "node:assert/strict";
import test from "node:test";
import {moveArea, resizeArea} from "../app/dashboard/editor_area.mjs";

const domain = [-79.125, -11.375, -75.875, -7.125];
const area = [-78.125, -10.125, -76.875, -8.875];
const step = [0.25, 0.25];

test("moving translates the entire rectangle and stops at the domain edges", () => {
    assert.deepEqual(moveArea(area, domain, .25, -.5), [-77.875, -10.625, -76.625, -9.375]);
    assert.deepEqual(moveArea(area, domain, -99, 99), [-79.125, -8.375, -77.875, -7.125]);
    assert.deepEqual(area, [-78.125, -10.125, -76.875, -8.875]);
});

test("edges resize one axis and corners resize both axes", () => {
    assert.deepEqual(resizeArea(area, domain, step, "e", -76.5, -8), [-78.125, -10.125, -76.5, -8.875]);
    assert.deepEqual(resizeArea(area, domain, step, "nw", -79, -8), [-79, -10.125, -76.875, -8]);
});

test("resizing preserves a minimum cell and cannot exceed the domain", () => {
    assert.deepEqual(resizeArea(area, domain, step, "sw", -75, -7), [-77.125, -9.125, -76.875, -8.875]);
    assert.deepEqual(resizeArea(area, domain, step, "ne", 100, 100), [-78.125, -10.125, -75.875, -7.125]);
});
