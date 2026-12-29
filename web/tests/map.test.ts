import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import type { CountryShapes, District, MetroFile, Shapes } from "../src/data.ts";
import { BURDEN_LIMIT, isAbove } from "../src/lib/affordability.ts";
import { areaTowards, isWholeMap, keepOnMap, MOST_ZOOM, nearestArea, type Point, showPoint, stepIndex, STEPS, viewOfBox, wholeMap, zoom } from "../src/lib/map.ts";

const read = (name: string) => JSON.parse(readFileSync(new URL(`../public/data/${name}`, import.meta.url), "utf-8"));
const file: CountryShapes = read("map.json");
const { metros }: MetroFile = read("metros.json");
const SIZE = { width: 1000, height: 600 };

test("the map has one shape for every metro area, in one of its states", () => {
  assert.deepEqual(file.areas.map(({ code }) => code).sort(), metros.map(({ code }) => code).sort());
  for (const { code, at, path } of file.areas) {
    const { name } = metros.find((metro) => metro.code === code)!;
    const states = name.match(/, ([A-Z-]+)/)![1]!.split("-");
    const isInside = states.some((state) => {
      const [x, y, width, height] = file.states.find((item) => item.code === state)!.box;
      return at[0] >= x && at[0] <= x + width && at[1] >= y && at[1] <= y + height;
    });
    assert.ok(isInside, name);
    assert.match(path, /^M\d+ \d+l[-\d ]+z/, name);
  }
});

test("a metro area with two or more districts has a map with all of them", () => {
  const districts: District[] = read("districts.json");
  const byMetro = Map.groupBy(districts, ({ metro }) => metro);
  assert.ok([...byMetro.values()].filter(({ length }) => length > 1).length > 200);
  for (const [metro, members] of byMetro) {
    assert.ok(metros.some(({ code }) => code === metro), metro);
    if (members.length < 2) continue;
    const { areas, width, height }: Shapes = read(`districts/${metro}.json`);
    for (const { code, name } of members) {
      const area = areas.find((item) => item.code === code);
      assert.ok(area && area.at[0] >= 0 && area.at[0] <= width && area.at[1] >= 0 && area.at[1] <= height, name);
    }
  }
});

test("the colors change side at the limit of 30%", () => {
  const firstAbove = STEPS.indexOf(BURDEN_LIMIT) + 1;
  for (const share of [0, 20, 20.1, 29.9, 30, 30.01, 45, 45.1, 200]) assert.equal(stepIndex(share) >= firstAbove, isAbove({ share }), String(share));
  assert.equal(stepIndex(20), 0);
  assert.equal(stepIndex(200), STEPS.length);
});

test("zooming keeps the middle and stops at the limits", () => {
  const whole = wholeMap(SIZE);
  assert.deepEqual(zoom(whole, 2, SIZE), { x: 250, y: 150, width: 500 });
  assert.deepEqual(zoom(zoom(whole, 2, SIZE), 0.5, SIZE), whole);
  assert.deepEqual(zoom(whole, 0.5, SIZE), whole);
  assert.equal(zoom(whole, 1000, SIZE).width, SIZE.width / MOST_ZOOM);
});

test("the map cannot be dragged off the screen", () => {
  assert.deepEqual(keepOnMap({ x: -50, y: 9000, width: 500 }, SIZE), { x: 0, y: 300, width: 500 });
});

test("a state is shown whole", () => {
  for (const { box, name } of file.states) {
    const view = viewOfBox(box, file);
    const height = (view.width / file.width) * file.height;
    assert.ok(view.x <= box[0] && view.y <= box[1] && view.x + view.width >= box[0] + box[2] && view.y + height >= box[1] + box[3], name);
    assert.equal(isWholeMap(view, file), false, name);
  }
});

test("a point is brought into view only when it is outside", () => {
  const view = { x: 0, y: 0, width: 500 };
  assert.equal(showPoint(view, [400, 200], SIZE), view);
  assert.deepEqual(showPoint(view, [700, 200], SIZE), { x: 450, y: 50, width: 500 });
});

const area = (code: string, at: Point) => ({ code, at });
const PLACES = [area("middle", [50, 50]), area("right", [80, 55]), area("far right", [95, 50]), area("up", [55, 10]), area("left", [10, 45])];

test("a pointer finds the nearest area, but not one far away", () => {
  assert.equal(nearestArea(PLACES, [78, 50], 10)?.code, "right");
  assert.equal(nearestArea(PLACES, [50, 90], 10), undefined);
});

test("the arrow keys go to the next area in their direction, and stay at the edge", () => {
  assert.equal(areaTowards(PLACES, PLACES[0]!, "ArrowRight").code, "right");
  assert.equal(areaTowards(PLACES, PLACES[0]!, "ArrowUp").code, "up");
  assert.equal(areaTowards(PLACES, PLACES[0]!, "ArrowLeft").code, "left");
  assert.equal(areaTowards(PLACES, PLACES[2]!, "ArrowRight").code, "far right");
});
