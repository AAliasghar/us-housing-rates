import { use } from "react";

import { loadMap } from "../data.ts";
import type { Place } from "../lib/places.ts";
import { PlaceMap } from "./PlaceMap.tsx";

export const CountryMap = ({ places }: { places: Place[] }) => <PlaceMap label="Map of the metro areas" map={use(loadMap())} places={places} kind="metro area" />;
