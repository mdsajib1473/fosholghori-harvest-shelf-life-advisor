/**
 * FosholGhori design tokens. Defined once here; see AGENT.md section 8.
 * The default palette, font sizes, radii and shadows are replaced, not
 * extended, so off-system values (default blue, big shadows) cannot be used.
 * scripts/check_contrast.py reads the same hex values; keep them in step.
 */
module.exports = {
  content: ["./templates/**/*.html", "./apps/**/templates/**/*.html", "./apps/**/templatetags/*.py"],
  // Button variants are chosen by a template variable, so name them here.
  safelist: ["btn-primary", "btn-secondary", "btn-danger"],
  theme: {
    colors: {
      transparent: "transparent",
      current: "currentColor",
      white: "#FFFFFF",
      paper: "#F7F4EC",
      surface: "#FFFFFF",
      ink: "#1F3D2B",
      muted: "#5B6B60",
      line: "#D9D4C5",
      amber: { DEFAULT: "#B87F14", tint: "#FBF1DC", deep: "#7A4A00" },
      safe: { DEFAULT: "#2E7D4F", tint: "#E7F3EB", deep: "#1B5E36" },
      unsafe: { DEFAULT: "#B42318", tint: "#FCEBE9", deep: "#8A1A12" },
    },
    fontFamily: {
      sans: ['"Noto Sans Bengali"', '"Nirmala UI"', '"Vrinda"', "system-ui", "-apple-system", '"Segoe UI"', "Roboto", "sans-serif"],
    },
    fontSize: {
      sm: ["14px", { lineHeight: "1.5" }],
      base: ["16px", { lineHeight: "1.6" }],
      lg: ["20px", { lineHeight: "1.4" }],
      xl: ["28px", { lineHeight: "1.25" }],
      // Display steps, home page only.
      "2xl": ["32px", { lineHeight: "1.2" }],
      "3xl": ["44px", { lineHeight: "1.15" }],
      "4xl": ["56px", { lineHeight: "1.1" }],
    },
    borderRadius: {
      none: "0",
      DEFAULT: "6px",
      // Photos only.
      photo: "12px",
      full: "9999px",
    },
    boxShadow: {
      none: "none",
      dropdown: "0 4px 12px rgba(31, 61, 43, 0.12)",
    },
    extend: {
      minHeight: { tap: "44px" },
      minWidth: { tap: "44px" },
      transitionDuration: { fade: "150ms" },
    },
  },
  plugins: [],
};
