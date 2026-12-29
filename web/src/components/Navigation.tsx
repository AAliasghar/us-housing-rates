import { Icon } from "@astryxdesign/core/Icon";
import { IconButton } from "@astryxdesign/core/IconButton";
import { useTheme } from "@astryxdesign/core/theme";
import { TopNav, TopNavHeading, TopNavItem } from "@astryxdesign/core/TopNav";
import { CodeXml, Moon, Sun } from "lucide-react";

import type { Route } from "../router.ts";
import type { ColorMode } from "../useColorMode.ts";
import { Logo } from "./Logo.tsx";
import { MetroSearch } from "./MetroSearch.tsx";
import { CODE_URL } from "./PageLayout.tsx";

function ModeButton({ onModeChange }: { onModeChange: (mode: ColorMode) => void }) {
  const next = useTheme().mode === "dark" ? "light" : "dark";
  return (
    <IconButton
      label={`Switch to ${next} mode`}
      tooltip={`Switch to ${next} mode`}
      variant="ghost"
      icon={<Icon icon={next === "dark" ? Moon : Sun} />}
      onClick={() => onModeChange(next)}
    />
  );
}

/** One row above every page. On a phone the links move into a menu. */
export function Navigation({ route, onModeChange }: { route: Route; onModeChange: (mode: ColorMode) => void }) {
  return (
    <TopNav
      heading={<TopNavHeading logo={<Logo />} heading="US housing" headingHref="#/" />}
      startContent={
        <>
          <TopNavItem label="All metro areas" href="#/" isSelected={route.page === "overview"} />
          <TopNavItem label="Method and limits" href="#/method" isSelected={route.page === "method"} />
        </>
      }
      endContent={
        <>
          <MetroSearch />
          <ModeButton onModeChange={onModeChange} />
          <IconButton label="Code on GitHub" tooltip="Code on GitHub" variant="ghost" icon={<Icon icon={CodeXml} />} href={CODE_URL} />
        </>
      }
    />
  );
}
