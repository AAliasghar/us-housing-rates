// Makes the shapes of the maps, ready to draw:
//
//     npm run map
//
// - public/data/map.json: the country with its metro areas
// - public/data/districts/<code>.json: the districts of one metro area, when it has two or more
// - ../dbt/seeds/district_metros.csv: which metro area each district belongs to
//
// The shapes come from the Census Bureau (cartographic boundary files, public domain). They only
// change when the government redraws the areas, so the results are part of the repo.
// mapshaper simplifies the layers together, which keeps shared borders shared.

import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { formatMetro } from "../src/lib/format.ts";

const YEAR = 2025;
/** The districts ("PUMAs") are drawn once in ten years, after each census. */
const DISTRICT_YEAR = 2020;
const SOURCE = "https://www2.census.gov/geo/tiger";
const MAPSHAPER = "mapshaper@0.8.37";

/** The size of the drawing. Whole numbers are exact enough at this size, and short. */
const WIDTH = 4000;
const DISTRICT_WIDTH = 2000;
/** Details smaller than this many metres are left out of the districts. */
const DETAIL = 150;

type Point = [number, number];
type Geometry = { type: "LineString" | "MultiLineString" | "Polygon" | "MultiPolygon" | "GeometryCollection"; coordinates?: unknown; geometries?: Geometry[] };
type Feature = { geometry: Geometry; properties: Record<string, string> };

const metros: { code: string; name: string }[] = JSON.parse(readFileSync("public/data/metros.json", "utf-8")).metros;
const folder = mkdtempSync(join(tmpdir(), "map-"));

/** Download a boundary file. The number is its scale: 5m for the country, 500k has more detail. */
async function download(layer: string, scale: "5m" | "500k", year = YEAR): Promise<string> {
  const name = `cb_${year}_us_${layer}_${scale}`;
  const response = await fetch(`${SOURCE}/GENZ${year}/shp/${name}.zip`);
  if (!response.ok) throw new Error(`${name}: HTTP ${response.status}`);
  writeFileSync(join(folder, `${name}.zip`), Buffer.from(await response.arrayBuffer()));
  return name;
}

function mapshaper(steps: string) {
  execFileSync("npx", ["--yes", MAPSHAPER, ...steps.trim().split(/\s+/)], { cwd: folder, stdio: "inherit", shell: process.platform === "win32" });
}

const [cbsa, metdiv, state, cbsaFine, metdivFine, puma] = (await Promise.all([
  download("cbsa", "5m"),
  download("metdiv", "5m"),
  download("state", "5m"),
  download("cbsa", "500k"),
  download("metdiv", "500k"),
  download("puma20", "500k", DISTRICT_YEAR),
])) as [string, string, string, string, string, string];

writeFileSync(join(folder, "codes.csv"), `code,keep\n${metros.map(({ code }) => `${code},yes`).join("\n")}\n`);

/** The metro areas of the page as one layer. FHFA splits the largest ones, and those parts are in a file of their own. */
const keepMetros = (whole: string, parts: string) => `
  -each target=${whole} code=CBSAFP
  -each target=${parts} code=METDIVFP
  -join target=${whole},${parts} codes.csv keys=code,code string-fields=code
  -filter target=${whole},${parts} keep=='yes'
  -merge-layers target=${whole},${parts} force name=metros
`;

// The numbers of the territories start with 6 or 7. There is no "<" or "|" here, because Windows
// would read those as commands of its own.
mapshaper(`
  -i ${cbsa}.zip ${metdiv}.zip ${state}.zip combine-files
  ${keepMetros(cbsa, metdiv)}
  -filter target=${state} [6,7].indexOf(+STATEFP.charAt(0))==-1 name=states
  -proj target=* albersusa
  -simplify target=* interval=1800 keep-shapes
  -innerlines target=states + name=borders
  -dissolve target=states + name=land
  -o target=* format=geojson .
`);
// "pieces" cuts the districts along the borders of the metro areas, to measure how much of a district is in which.
mapshaper(`
  -i ${cbsaFine}.zip ${metdivFine}.zip ${puma}.zip combine-files
  ${keepMetros(cbsaFine, metdivFine)}
  -each target=${puma} district=GEOID20
  -rename-layers target=${puma} districts
  -union target=districts,metros + name=pieces
  -each target=pieces area=this.area
  -filter-fields target=pieces district,code,area
  -o target=pieces pieces.csv
  -simplify target=districts,metros interval=${DETAIL} keep-shapes
  -o target=metros format=geojson outlines.json
  -o target=districts format=geojson districts.json
`);

const read = (layer: string): Feature[] => {
  const file = JSON.parse(readFileSync(join(folder, `${layer}.json`), "utf-8"));
  return file.features ?? file.geometries.map((geometry: Geometry) => ({ geometry, properties: {} }));
};
const lines = (geometry: Geometry): Point[][] => {
  if (geometry.type === "GeometryCollection") return geometry.geometries!.flatMap(lines);
  if (geometry.type === "LineString") return [geometry.coordinates as Point[]];
  if (geometry.type === "MultiPolygon") return (geometry.coordinates as Point[][][]).flat();
  return geometry.coordinates as Point[][];
};

const [metroShapes, states, borders, land, outlines, districts] = ["metros", "states", "borders", "land", "outlines", "districts"].map(read) as [
  Feature[],
  Feature[],
  Feature[],
  Feature[],
  Feature[],
  Feature[],
];
const pieces = readFileSync(join(folder, "pieces.csv"), "utf-8").trim().split(/\r?\n/);
rmSync(folder, { recursive: true });

type Place = (point: Point) => Point;

/** Fits points into a drawing of this width, with north at the top. */
function frame(points: Point[], width: number): { place: Place; height: number } {
  const range = (axis: 0 | 1) => points.reduce(([low, high], point) => [Math.min(low, point[axis]), Math.max(high, point[axis])], [Infinity, -Infinity]) as Point;
  const [west, east] = range(0);
  const [south, north] = range(1);
  const scale = width / (east - west);
  return { place: ([x, y]) => [Math.round((x - west) * scale), Math.round((north - y) * scale)], height: Math.ceil((north - south) * scale) };
}

/** The largest part of a shape. Far islands would make the frame of a city much too large. */
const mainland = (feature: Feature): Point[] => lines(feature.geometry).reduce((best, line) => (ringSize(line) > ringSize(best) ? line : best));
const ringSize = (ring: Point[]) => Math.abs(ring.slice(1).reduce((sum, [x, y], i) => sum + ring[i]![0] * y - x * ring[i]![1], 0));

/** The shape as an SVG path, with each point as the distance from the one before. */
function path(features: Feature[], place: Place): string {
  let text = "";
  for (const line of features.flatMap(({ geometry }) => lines(geometry))) {
    const isRing = line.length > 3 && line[0]!.join() === line.at(-1)!.join();
    let [x, y] = place(line[0]!);
    let steps = "";
    for (const point of line.slice(1, isRing ? -1 : undefined)) {
      const [nextX, nextY] = place(point);
      if (nextX === x && nextY === y) continue;
      steps += `${nextX - x < 0 || !steps ? "" : " "}${nextX - x}${nextY - y < 0 ? "" : " "}${nextY - y}`;
      [x, y] = [nextX, nextY];
    }
    if (steps) text += `M${place(line[0]!).join(" ")}l${steps}${isRing ? "z" : ""}`;
  }
  return text;
}

/** West, north, width and height of a shape. */
function box(feature: Feature, place: Place): [number, number, number, number] {
  const points = lines(feature.geometry).flat().map(place);
  const [xs, ys] = [points.map(([x]) => x), points.map(([, y]) => y)];
  const [x, y] = [Math.min(...xs), Math.min(...ys)];
  return [x, y, Math.max(...xs) - x, Math.max(...ys) - y];
}

/** The middle of the largest part of a shape, so that the label of an area with islands is on its mainland. */
function middle(feature: Feature, place: Place): Point {
  let best = { size: 0, at: [0, 0] as Point };
  for (const ring of lines(feature.geometry).map((line) => line.map(place))) {
    let [size, x, y] = [0, 0, 0];
    ring.slice(1).forEach(([x2, y2], i) => {
      const [x1, y1] = ring[i]!;
      const cross = x1 * y2 - x2 * y1;
      size += cross / 2;
      x += ((x1 + x2) * cross) / 6;
      y += ((y1 + y2) * cross) / 6;
    });
    if (Math.abs(size) > best.size) best = { size: Math.abs(size), at: [Math.round(x / size), Math.round(y / size)] };
  }
  return best.at;
}

const country = frame(land.flatMap(({ geometry }) => lines(geometry).flat()), WIDTH);
const areas = metros.map(({ code, name }) => {
  const shapes = metroShapes.filter(({ properties }) => properties.code === code);
  // The same rule as in the dbt model: a code with another name is another area.
  if (shapes.length !== 1 || shapes[0]!.properties.NAME !== formatMetro(name)) throw new Error(`No shape for ${code} ${name}`);
  return { code, at: middle(shapes[0]!, country.place), path: path(shapes, country.place) };
});
const map = {
  width: WIDTH,
  height: country.height,
  land: path(land, country.place),
  borders: path(borders, country.place),
  states: states
    .map((state) => ({ code: state.properties.STUSPS!, name: state.properties.NAME!, box: box(state, country.place) }))
    .sort((a, b) => a.name.localeCompare(b.name)),
};
const rows = (list: object[]) => `[\n${list.map((item) => `    ${JSON.stringify(item)}`).join(",\n")}\n  ]`;
const { states: stateRows, ...rest } = map;
const head = Object.entries(rest).map(([key, value]) => `  "${key}": ${JSON.stringify(value)},\n`).join("");
writeFileSync("public/data/map.json", `{\n${head}  "states": ${rows(stateRows)},\n  "areas": ${rows(areas)}\n}\n`);
console.log(`Saved ${areas.length} metro areas and ${stateRows.length} states to public/data/map.json`);

// A district belongs to the metro area that holds at least half of its land. The others are in the countryside.
const parts = pieces.slice(1).map((line) => line.split(","));
const column = (name: string) => pieces[0]!.split(",").indexOf(name);
const sizes = new Map<string, Map<string, number>>();
for (const part of parts) {
  const [district, metro, size] = [part[column("district")]!, part[column("code")]!, Number(part[column("area")])];
  if (!district) continue;
  const known = sizes.get(district) ?? new Map<string, number>();
  known.set(metro, (known.get(metro) ?? 0) + size);
  sizes.set(district, known);
}
const homes = [...sizes]
  .map(([district, known]) => {
    const total = [...known.values()].reduce((sum, size) => sum + size, 0);
    const metro = [...known].find(([code, size]) => code && size >= total / 2)?.[0];
    return { district, metro };
  })
  .filter((home): home is { district: string; metro: string } => home.metro !== undefined)
  .sort((a, b) => a.district.localeCompare(b.district));
writeFileSync("../dbt/seeds/district_metros.csv", `district_code,metro_code\n${homes.map(({ district, metro }) => `${district},${metro}\n`).join("")}`);

const districtMaps = metros.flatMap(({ code }) => {
  const codes = new Set(homes.filter(({ metro }) => metro === code).map(({ district }) => district));
  if (codes.size < 2) return []; // one district is no comparison
  const outline = outlines.filter(({ properties }) => properties.code === code);
  const shapes = districts.filter(({ properties }) => codes.has(properties.district!));
  // One degree of longitude gets shorter towards the poles. At the size of a metro area this is the only correction it needs.
  const corners = [...outline, ...shapes].flatMap(mainland);
  const latitudes = corners.map(([, y]) => y);
  const shrink = Math.cos((((Math.min(...latitudes) + Math.max(...latitudes)) / 2) * Math.PI) / 180);
  const flat = ([x, y]: Point): Point => [x * shrink, y];
  const { place, height } = frame(corners.map(flat), DISTRICT_WIDTH);
  const at = (point: Point) => place(flat(point));
  return [
    {
      code,
      width: DISTRICT_WIDTH,
      height,
      land: path(outline, at),
      areas: shapes.map((shape) => ({ code: shape.properties.district!, at: middle(shape, at), path: path([shape], at) })),
    },
  ];
});
rmSync("public/data/districts", { recursive: true, force: true });
mkdirSync("public/data/districts");
for (const { code, areas, ...rest } of districtMaps) {
  const head = Object.entries(rest).map(([key, value]) => `  "${key}": ${JSON.stringify(value)},\n`).join("");
  writeFileSync(`public/data/districts/${code}.json`, `{\n${head}  "areas": ${rows(areas)}\n}\n`);
}
console.log(`Saved ${homes.length} districts in metro areas, and maps of ${districtMaps.length} metro areas with two or more`);
