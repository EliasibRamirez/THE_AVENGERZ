import assert from "node:assert/strict";
import test from "node:test";
import {moveArea, resizeArea, readDraft, writeDraft} from "../app/dashboard/editor_area.mjs";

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

test("malformed or stale drafts do not prevent mounting the editor", () => {
    assert.equal(readDraft("a", {getItem: () => "{broken"}), null);
    assert.equal(readDraft("a", {getItem: () => JSON.stringify({id: "b", bounds: area})}), null);
    assert.equal(readDraft("a", {getItem: () => JSON.stringify({id: "a", bounds: [1, 2]})}), null);
});

test("blocked session storage keeps the editor usable in memory", () => {
    const blocked = {getItem() {throw new Error("blocked");}, setItem() {throw new Error("blocked");},
                     removeItem() {throw new Error("blocked");}};
    assert.equal(readDraft("a", blocked), null);
    assert.equal(writeDraft({id: "a", bounds: area}, blocked), false);
    assert.equal(writeDraft(null, blocked), false);
});

test("valid drafts round trip and applying clears only the editor draft", () => {
    const values = new Map([["unrelated", "preserved"]]);
    const storage = {getItem: key => values.get(key), setItem: (key, value) => values.set(key, value),
                     removeItem: key => values.delete(key)};
    const draft = {id: "a", bounds: area};
    assert.equal(writeDraft(draft, storage), true);
    assert.deepEqual(readDraft("a", storage), draft);
    assert.equal(writeDraft(null, storage), true);
    assert.equal(readDraft("a", storage), null);
    assert.equal(values.get("unrelated"), "preserved");
});
