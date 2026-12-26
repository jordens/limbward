import js from "@eslint/js";
import globals from "globals";

export default [
  js.configs.recommended,
  { rules: { "max-params": ["error", 5] } },
  {
    files: ["limbward/static/*.js"],
    languageOptions: { sourceType: "script", globals: globals.browser },
    rules: { "no-unused-vars": ["error", { ignoreRestSiblings: true }] },
  },
  {
    files: ["limbward/static/station-{editor,map,plan,report,requests}.js"],
    languageOptions: { sourceType: "module" },
  },
  {
    files: ["**/*.mjs"],
    languageOptions: { globals: globals.node },
  },
  {
    files: ["tests/browser/*.mjs"],
    languageOptions: { globals: globals.browser },
  },
];
