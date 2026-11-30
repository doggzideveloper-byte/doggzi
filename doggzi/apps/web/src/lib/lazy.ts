import { lazy, useEffect, type ComponentType } from "react";

/** A lazily loaded component that can also be fetched ahead of time (e.g. a drawer that opens on tap). */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function lazyWithPreload<T extends ComponentType<any>>(load: () => Promise<T>) {
  let p: Promise<T> | undefined;
  const preload = () => (p ??= load());
  return Object.assign(lazy(() => preload().then((c) => ({ default: c }))), { preload });
}

/** Fetch these chunks once the page is idle, so they are ready before the first tap. */
export function usePreloadWhenIdle(...items: { preload: () => unknown }[]) {
  useEffect(() => {
    const run = () => items.forEach((i) => i.preload());
    const id = "requestIdleCallback" in window ? window.requestIdleCallback(run, { timeout: 4000 }) : globalThis.setTimeout(run, 2500);
    return () => ("cancelIdleCallback" in window ? window.cancelIdleCallback(id as number) : globalThis.clearTimeout(id as number));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
}
