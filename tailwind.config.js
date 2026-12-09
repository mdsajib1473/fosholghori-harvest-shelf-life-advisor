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
      // Page background, cards, text, secondary text, hairline (cards and dividers only).
      paper: "#F6F8F7",
      surface: "#FFFFFF",
      ink: "#12211C",
      muted: "#4B5C56",
      line: "#D5DEDA",
      // Buttons, links, focus ring and accents on light surfaces.
      primary: { DEFAULT: "#0B5C6E", tint: "#E6F0F2" },
      // Dark bands: white text, soft text, lime accent (dark surfaces or decoration only).
      band: { DEFAULT: "#0B2F3A", soft: "#C9DADF" },
      lime: "#7CC62E",
      // Risk colors. Amber is for the Tight state only.
      amber: { DEFAULT: "#B87F14", tint: "#FBF1DC", deep: "#7A4A00" },
      safe: { DEFAULT: "#2E7D4F", tint: "#E7F3EB", deep: "#1B5E36" },
      unsafe: { DEFAULT: "#B42318", tint: "#FCEBE9", deep: "#8A1A12" },
    },
    // The stacks live in CSS variables (static/src/app.css) so a font is swapped in one line.
    fontFamily: {
      sans: "var(--font-body)",
      display: "var(--font-display)",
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
      dropdown: "0 4px 12px rgba(18, 33, 28, 0.12)",
    },
    extend: {
      minHeight: { tap: "44px" },
      minWidth: { tap: "44px" },
      transitionDuration: { fade: "150ms" },
    },
  },
  plugins: [],
};
