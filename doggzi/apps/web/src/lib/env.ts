/** doggzi.com and demo.doggzi.com proxy to the same web container -- one build serves both, so
 * this is a runtime hostname check, not a build-time flag. Draft/placeholder content stays
 * visible on demo (and local dev) for review; doggzi.com always hides it. */
export const isProd = typeof window !== "undefined" && window.location.hostname === "doggzi.com";
export const showDrafts = !isProd;
