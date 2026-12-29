import { Text } from "@astryxdesign/core/Text";
import { VStack } from "@astryxdesign/core/Stack";
import { use, useMemo } from "react";

import { type District, loadDistrictMap, type Metro } from "../data.ts";
import { calculate } from "../lib/affordability.ts";
import { formatMetro, formatShare } from "../lib/format.ts";
import { districtPlace } from "../lib/places.ts";
import { useSettings } from "../settings.ts";
import { PlaceMap } from "./PlaceMap.tsx";
import { PlaceTable } from "./PlaceTable.tsx";

/** The parts of a metro area on a map and in a table, with home values of the survey year. */
export function Districts({ metro, districts, year }: { metro: Metro; districts: District[]; year: number }) {
  const map = use(loadDistrictMap(metro.code));
  const { settings } = useSettings();
  const places = useMemo(
    () => districts.map((district) => districtPlace(calculate({ ...district, home_price: district.home_value }, settings))),
    [districts, settings],
  );
  const whole = calculate({ ...metro, home_price: metro.home_value }, settings);
  return (
    <VStack gap={5}>
      <Text color="secondary">
        No official source follows home prices in each district, so the districts use the home values of {year}. With those, the whole metro area is at{" "}
        {formatShare(whole.share)}. A district has fewer answers than a metro area, so its numbers are less exact.
      </Text>
      <PlaceMap label={`Map of the districts of ${formatMetro(metro.name)}`} map={map} places={places} kind="district" />
      <PlaceTable label="Districts" places={places} kind={["district", "districts"]} priceTitle={`Value ${year}`} example="Name of a district" />
    </VStack>
  );
}
