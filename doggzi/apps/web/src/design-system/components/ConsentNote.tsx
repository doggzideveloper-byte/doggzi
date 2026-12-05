import { Link } from "react-router-dom";

/** Shown under the phone field on every guest checkout (Marketplace, Services, Fresh Food). */
export function ConsentNote() {
  return (
    <p style={{ margin: 0, fontSize: "0.75rem", lineHeight: 1.5, color: "var(--ink-75)" }}>
      We'll use your number to confirm your order and may contact you about it. See our{" "}
      <Link to="/privacy" target="_blank" rel="noopener noreferrer" style={{ fontWeight: 600 }}>Privacy Policy</Link>.
    </p>
  );
}
