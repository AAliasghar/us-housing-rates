// Places on a map, in the color of their share of income.
// Mouse: point at a place for its numbers, click to open it, drag to move the map after zooming in.
// Touch: tap for the numbers, with a button to open the place. Keyboard: arrow keys, Enter, + and -.
// A place without a page of its own (a district) is only chosen.

import { Button } from "@astryxdesign/core/Button";
import { Card } from "@astryxdesign/core/Card";
import { useMediaQuery } from "@astryxdesign/core/hooks";
import { Icon } from "@astryxdesign/core/Icon";
import { IconButton } from "@astryxdesign/core/IconButton";
import { Selector } from "@astryxdesign/core/Selector";
import { HStack, Stack, StackItem, VStack } from "@astryxdesign/core/Stack";
import { Text } from "@astryxdesign/core/Text";
import { focusOutlineStyles } from "@astryxdesign/core/utils";
import { Maximize, Minus, Plus } from "lucide-react";
import { type KeyboardEvent, memo, type PointerEvent, useMemo, useRef, useState } from "react";

import { useKeptState } from "../backButton.ts";
import type { CountryShapes, Shapes as MapShapes } from "../data.ts";
import { formatDollars, formatPoints, formatPrice, formatShare } from "../lib/format.ts";
import {
  type Area,
  areaTowards,
  isDirection,
  isWholeMap,
  keepOnMap,
  MOST_ZOOM,
  nearestArea,
  type Point,
  showPoint,
  stepIndex,
  STEPS,
  type View,
  viewOfBox,
  wholeMap,
  zoom,
} from "../lib/map.ts";
import type { Place } from "../lib/places.ts";
import { useIsPhone } from "../lib/useScreen.ts";
import { useWidth } from "../lib/useWidth.ts";
import { STEP_COLORS } from "./colors.ts";
import { LegendItem } from "./LegendItem.tsx";

const LAND = "var(--color-background-gray)";
/** Larger than this, the map would not fit on a normal screen together with the slider. */
const MOST_WIDTH = 1100;
const MOST_HEIGHT = 690;
/** How close to the middle of a small area the pointer has to be, in pixels. */
const REACH = { mouse: 8, touch: 22 };
/** A shaky click moves a little. More than this many pixels is a drag. */
const DRAG = 5;

const STEP_LABELS = [`Up to ${STEPS[0]}%`, ...STEPS.slice(1).map((to, i) => `${STEPS[i]} to ${to}%`), `Above ${STEPS.at(-1)}%`];

interface Props {
  /** What screen readers call the map. */
  label: string;
  map: MapShapes | CountryShapes;
  places: Place[];
  /** "metro area" or "district" */
  kind: string;
}

export function PlaceMap({ label, map, places: list, kind }: Props) {
  const isPhone = useIsPhone();
  const isStill = useMediaQuery("(prefers-reduced-motion: reduce)");
  const [ref, width] = useWidth<HTMLElement>();
  const [{ view, state }, show] = useKeptState<{ view: View; state?: string }>("map", { view: wholeMap(map) });
  const [hover, setHover] = useState<{ code: string; at: Point } | null>(null);
  const [chosen, setChosen] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const press = useRef<{ id: number; from: Point; view: View; isDrag: boolean } | null>(null);

  const places = useMemo(() => new Map(list.map((place) => [place.code, place])), [list]);
  // A district without a value has a shape but no place. The pointer and the keys pass over it.
  const shown = useMemo(() => map.areas.filter(({ code }) => places.has(code)), [map, places]);
  const areas = useMemo(() => new Map(shown.map((area) => [area.code, area])), [shown]);
  const states = "states" in map ? map.states : [];
  const canOpen = list.some(({ href }) => href);
  const open = (code: string) => {
    const href = places.get(code)?.href;
    if (href) location.hash = href;
    else setChosen(code);
  };
  const height = Math.round((width / map.width) * map.height);
  const unit = width > 0 ? view.width / width : 1; // how much of the map one pixel shows
  const isWhole = isWholeMap(view, map);
  const marked = hover?.code ?? chosen;

  // The chosen place stays in the picture.
  const zoomBy = (factor: number) => {
    const next = zoom(view, factor, map);
    const area = chosen === null ? undefined : areas.get(chosen);
    show({ view: area ? showPoint(next, area.at, map) : next });
  };

  const pixel = (event: PointerEvent): Point => {
    const box = event.currentTarget.getBoundingClientRect();
    return [event.clientX - box.left, event.clientY - box.top];
  };
  const areaAt = (event: PointerEvent, reach: number) => {
    const direct = event.target instanceof SVGElement ? event.target.dataset.code : undefined;
    const [x, y] = pixel(event);
    return direct ?? nearestArea(shown, [view.x + x * unit, view.y + y * unit], reach * unit)?.code ?? null;
  };

  const onPointerDown = (event: PointerEvent) => {
    if (event.isPrimary && event.button === 0) press.current = { id: event.pointerId, from: pixel(event), view, isDrag: false };
  };
  const onPointerMove = (event: PointerEvent) => {
    const at = pixel(event);
    const start = press.current;
    if (start?.id === event.pointerId && !isWhole) {
      const [dx, dy] = [at[0] - start.from[0], at[1] - start.from[1]];
      if (!start.isDrag && Math.hypot(dx, dy) > DRAG) {
        start.isDrag = true;
        event.currentTarget.setPointerCapture(event.pointerId);
        setIsDragging(true);
        setHover(null);
      }
      if (start.isDrag) return show({ view: keepOnMap({ ...start.view, x: start.view.x - dx * unit, y: start.view.y - dy * unit }, map), state });
    }
    if (event.pointerType !== "mouse") return;
    const code = areaAt(event, REACH.mouse);
    setHover(code ? { code, at } : null);
  };
  const endPress = () => {
    press.current = null;
    setIsDragging(false);
  };
  const onPointerUp = (event: PointerEvent) => {
    const start = press.current;
    endPress();
    if (!start || start.isDrag) return;
    const [x, y] = pixel(event);
    if (Math.hypot(x - start.from[0], y - start.from[1]) > DRAG * 2) return;
    const isMouse = event.pointerType === "mouse";
    const code = areaAt(event, isMouse ? REACH.mouse : REACH.touch);
    if (isMouse && code) open(code);
    else setChosen(code);
  };

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    if (isDirection(event.key)) {
      const from = chosen === null ? undefined : areas.get(chosen);
      const middle: Point = [view.x + view.width / 2, view.y + (height * unit) / 2];
      const next: Area = from ? areaTowards(shown, from, event.key) : nearestArea(shown, middle)!;
      setHover(null);
      setChosen(next.code);
      show({ view: showPoint(view, next.at, map), state });
    } else if (event.key === "Enter" && chosen) open(chosen);
    else if (event.key === "Escape") setChosen(null);
    else if (event.key === "+" || event.key === "=") zoomBy(2);
    else if (event.key === "-") zoomBy(0.5);
    else return;
    event.preventDefault();
  };

  return (
    <VStack gap={3}>
      <HStack gap={2} vAlign="center">
        {states.length > 0 && (
          <StackItem size={isPhone ? "fill" : undefined}>
            <Selector
              label="Go to a state"
              isLabelHidden
              placeholder="Go to a state"
              hasSearch
              searchPlaceholder="Name of a state"
              options={states.map(({ code, name }) => ({ value: code, label: name }))}
              value={state}
              onChange={(code: string | null) => {
                const box = states.find((item) => item.code === code)?.box;
                if (box && code) show({ view: viewOfBox(box, map), state: code });
              }}
              width={isPhone ? "100%" : 220}
            />
          </StackItem>
        )}
        <IconButton label="Zoom in" icon={<Icon icon={Plus} />} isDisabled={view.width <= map.width / MOST_ZOOM} onClick={() => zoomBy(2)} />
        <IconButton label="Zoom out" icon={<Icon icon={Minus} />} isDisabled={isWhole} onClick={() => zoomBy(0.5)} />
        <IconButton label="Show the whole map" icon={<Icon icon={Maximize} />} isDisabled={isWhole} onClick={() => show({ view: wholeMap(map) })} />
      </HStack>
      <HStack gap={3} wrap="wrap">
        {STEP_LABELS.map((label, i) => (
          <LegendItem key={label} color={STEP_COLORS[i]!} label={label} />
        ))}
        <LegendItem color={LAND} label={`No ${kind}`} />
      </HStack>
      <VStack
        ref={ref}
        xstyle={focusOutlineStyles.focusVisible}
        width="100%"
        maxWidth={Math.round(Math.min(MOST_WIDTH, (MOST_HEIGHT * map.width) / map.height))}
        style={{ position: "relative", aspectRatio: `${map.width} / ${map.height}`, borderRadius: "var(--radius-element)", alignSelf: "center" }}
        role="application"
        tabIndex={0}
        aria-label={`${label}. The arrow keys choose a ${kind}${canOpen ? ", Enter opens it" : ""}, plus and minus zoom. The table below holds the same numbers.`}
        onKeyDown={onKeyDown}
      >
        {width > 0 && (
          <svg
            width="100%"
            height={height}
            viewBox={`0 0 ${width} ${height}`}
            aria-hidden="true"
            style={{
              display: "block",
              touchAction: isWhole ? "pan-y pinch-zoom" : "pinch-zoom",
              userSelect: "none",
              cursor: isDragging ? "grabbing" : hover ? "pointer" : isWhole ? "default" : "grab",
            }}
            onPointerDown={onPointerDown}
            onPointerMove={onPointerMove}
            onPointerUp={onPointerUp}
            onPointerCancel={endPress}
            onPointerLeave={() => setHover(null)}
          >
            <g
              style={{
                transform: `translate(${-view.x / unit}px, ${-view.y / unit}px) scale(${1 / unit})`,
                transition: isDragging || isStill ? "none" : "transform 250ms ease-out",
              }}
            >
              <path d={map.land} fill={LAND} />
              <Shapes areas={shown} places={places} />
              {"borders" in map && <path d={map.borders} fill="none" stroke="var(--color-text-secondary)" strokeOpacity={0.5} vectorEffect="non-scaling-stroke" pointerEvents="none" />}
              {marked && (
                <path
                  d={areas.get(marked)!.path}
                  fill="none"
                  stroke="var(--color-text-primary)"
                  strokeWidth={2}
                  strokeLinejoin="round"
                  vectorEffect="non-scaling-stroke"
                  pointerEvents="none"
                />
              )}
            </g>
          </svg>
        )}
        {hover && <MapTooltip place={places.get(hover.code)!} at={hover.at} width={width} height={height} />}
      </VStack>
      <VStack aria-live="polite">
        {chosen ? (
          <ChosenPlace place={places.get(chosen)!} />
        ) : (
          <Text type="supporting">{isPhone ? `Tap a ${kind} to see its numbers. Zoom in for the small ones.` : `Point at a ${kind} to see its numbers${canOpen ? ", and click to open it" : ""}.`}</Text>
        )}
      </VStack>
    </VStack>
  );
}

/** Drawn again only when the numbers change, not when the pointer or the map moves. */
const Shapes = memo(function Shapes({ areas, places }: { areas: Area[]; places: Map<string, Place> }) {
  return areas.map(({ code, path }) => (
    <path
      key={code}
      data-code={code}
      d={path}
      fill={STEP_COLORS[stepIndex(places.get(code)!.share)]}
      stroke="var(--color-background-card)"
      strokeWidth={0.75}
      vectorEffect="non-scaling-stroke"
    />
  ));
});

function PlaceNumbers({ place: { title, within, share, margin, payment, price, income }, isShort = false }: { place: Place; isShort?: boolean }) {
  return (
    <VStack gap={0.5}>
      <Text weight="semibold">{title}</Text>
      {within && <Text type="supporting">{within}</Text>}
      <Text type="supporting">
        {formatShare(share)} of income{margin !== undefined && ` (${formatPoints(margin)})`}, {formatDollars(payment)} a month
      </Text>
      {!isShort && (
        <Text type="supporting">
          Typical home {formatPrice(price)}, typical income {formatDollars(income)} a year
        </Text>
      )}
    </VStack>
  );
}

function ChosenPlace({ place }: { place: Place }) {
  const isPhone = useIsPhone();
  return (
    <Stack direction={isPhone ? "vertical" : "horizontal"} gap={isPhone ? 3 : 6} vAlign={isPhone ? undefined : "center"}>
      <PlaceNumbers place={place} />
      {place.href && <Button label="Open this area" variant="primary" href={place.href} />}
    </Stack>
  );
}

function MapTooltip({ place, at: [x, y], width, height }: { place: Place; at: Point; width: number; height: number }) {
  return (
    <Card
      padding={3}
      elevation="med"
      aria-hidden="true"
      style={{
        position: "absolute",
        width: "max-content",
        maxWidth: 320,
        pointerEvents: "none",
        ...(x < width / 2 ? { left: x + 14 } : { right: width - x + 14 }),
        ...(y < height / 2 ? { top: y + 14 } : { bottom: height - y + 14 }),
      }}
    >
      <PlaceNumbers place={place} isShort />
    </Card>
  );
}
