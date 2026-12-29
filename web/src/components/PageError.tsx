import { Button } from "@astryxdesign/core/Button";
import { EmptyState } from "@astryxdesign/core/EmptyState";

export function PageError() {
  return (
    <EmptyState
      headingLevel={1}
      title="This page could not be loaded"
      description="Check the connection and try again."
      actions={<Button label="Try again" variant="primary" onClick={() => location.reload()} />}
    />
  );
}
