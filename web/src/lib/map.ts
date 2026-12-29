// The map without the drawing: what is where, which part is visible, and which color step a share has.

export type Point = readonly [x: number, y: number];
/** West, north, width and height, in the units of the map file. */
export type Box = readonly [x: number, y: number, width: number, height: number];
export type Area = { code: string; at: Point; path: string };
/** The visible part. Its shape is always the shape of the whole map, so the width says enough. */
export type View = { x: number; y: number; width: number };
type Size = { width: number; height: number };

/** The color steps in percent of income. The limit of 30% is an edge, so no color mixes both sides of it. */
export const STEPS = [20, 25, 30, 35, 45];

/** The color step of a share, from 0. The upper edge is inside, as in the chart: exactly 30% is not above the limit. */
export function stepIndex(share: number): number {
  const index = STEPS.findIndex((edge) => share <= edge);
  return index === -1 ? STEPS.length : index;
}

/** How far the reader can zoom in: the smallest areas are then as wide as a finger. */
export const MOST_ZOOM = 12;

export const wholeMap = (map: Size): View => ({ x: 0, y: 0, width: map.width });
export const isWholeMap = (view: View, map: Size) => view.width >= map.width;

/** The same view, moved and resized as little as needed to stay on the map. */
export function keepOnMap({ x, y, width }: View, map: Size): View {
  const size = Math.min(map.width, Math.max(map.width / MOST_ZOOM, width));
  const height = (size / map.width) * map.height;
  return { x: Math.min(map.width - size, Math.max(0, x)), y: Math.min(map.height - height, Math.max(0, y)), width: size };
}

const middleOf = ({ x, y, width }: View, map: Size): Point => [x + width / 2, y + ((width / map.width) * map.height) / 2];

/** A view of this width around a point. */
export function viewAround([x, y]: Point, width: number, map: Size): View {
  return keepOnMap({ x: x - width / 2, y: y - ((width / map.width) * map.height) / 2, width }, map);
}

/** 2 shows half as much, twice as large. The middle stays where it is. */
export const zoom = (view: View, factor: number, map: Size) =>
  viewAround(middleOf(view, map), Math.min(map.width, Math.max(map.width / MOST_ZOOM, view.width / factor)), map);

/** The view that shows a whole state, with some room around it. */
export function viewOfBox([x, y, width, height]: Box, map: Size): View {
  return viewAround([x + width / 2, y + height / 2], Math.max(width, (height / map.height) * map.width) * 1.2, map);
}

/** The view, moved to a point only if that point is not visible. */
export function showPoint(view: View, [x, y]: Point, map: Size): View {
  const height = (view.width / map.width) * map.height;
  const isVisible = x >= view.x && x <= view.x + view.width && y >= view.y && y <= view.y + height;
  return isVisible ? view : viewAround([x, y], view.width, map);
}

/** The area with its middle closest to a point, or undefined when all are further away than `limit`. */
export function nearestArea<T extends { at: Point }>(areas: T[], [x, y]: Point, limit = Infinity): T | undefined {
  let best: T | undefined;
  let distance = limit;
  for (const area of areas) {
    const next = Math.hypot(area.at[0] - x, area.at[1] - y);
    if (next <= distance) [best, distance] = [area, next];
  }
  return best;
}

const DIRECTIONS: Record<string, Point> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
export const isDirection = (key: string) => key in DIRECTIONS;

/** The next area in the direction of an arrow key. An area far to the side counts as further away. */
export function areaTowards<T extends { at: Point }>(areas: T[], from: T, key: string): T {
  const [dx, dy] = DIRECTIONS[key]!;
  let best = from;
  let distance = Infinity;
  for (const area of areas) {
    const [x, y] = [area.at[0] - from.at[0], area.at[1] - from.at[1]];
    const ahead = x * dx + y * dy;
    const aside = Math.abs(x * dy) + Math.abs(y * dx);
    if (ahead > 0 && aside <= ahead * 2 && ahead + 2 * aside < distance) [best, distance] = [area, ahead + 2 * aside];
  }
  return best;
}
