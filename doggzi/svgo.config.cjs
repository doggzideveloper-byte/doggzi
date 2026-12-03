// SVGO config for apps/web/public/brand/illustrations/style-a/*.svg: strip cruft (XML declarations,
// comments, editor metadata, redundant IDs) without touching anything that could change rendering —
// no shape/path merging or collapsing, viewBox kept, precision left at its default.
module.exports = {
  multipass: true,
  plugins: [
    {
      name: "preset-default",
      params: {
        overrides: {
          removeViewBox: false,
          convertShapeToPath: false,
          mergePaths: false,
          collapseGroups: false,
          convertPathData: false,
          cleanupIds: false,
        },
      },
    },
  ],
};
