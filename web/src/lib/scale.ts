// The arithmetic of a chart axis. No page access: easy to test.

function niceStep(range: number, round: boolean): number {
  const power = 10 ** Math.floor(Math.log10(range));
  const fraction = range / power;
  const [one, two, five] = round ? [1.5, 3, 7] : [1, 2, 5];
  return (fraction <= one! ? 1 : fraction <= two! ? 2 : fraction <= five! ? 5 : 10) * power;
}

/** Round tick values covering [min, max]. */
export function niceTicks(min: number, max: number, count = 5): number[] {
  if (min === max) {
    const pad = Math.abs(min) / 2 || 1;
    [min, max] = [min - pad, max + pad];
  }
  const step = niceStep(niceStep(max - min, false) / (count - 1), true);
  const ticks: number[] = [];
  for (let i = Math.floor(min / step); i * step < max + step * 0.999; i += 1) ticks.push(Number((i * step).toPrecision(12)));
  return ticks;
}
