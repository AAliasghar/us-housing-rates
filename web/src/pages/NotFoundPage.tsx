import { Button } from "@astryxdesign/core/Button";
import { EmptyState } from "@astryxdesign/core/EmptyState";

export function NotFoundPage() {
  return (
    <>
      <title>Not found · US housing</title>
      <EmptyState headingLevel={1} title="This page does not exist" actions={<Button label="See all metro areas" variant="primary" href="#/" />} />
    </>
  );
}

export function UnknownMetroPage({ code }: { code: string }) {
  return (
    <>
      <title>{`No data for ${code} · US housing`}</title>
      <EmptyState
        headingLevel={1}
        title={`No metro area has the code ${code}`}
        description="The codes change when the US government redraws the metro areas."
        actions={<Button label="See all metro areas" variant="primary" href="#/" />}
      />
    </>
  );
}
