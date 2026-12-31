export default function BrandMark({ size = 32, className = '' }) {
  return (
    <span className={`brand-mark-shell ${className}`} style={{ width: size, height: size }} aria-hidden="true">
      <svg viewBox="0 0 48 48" className="brand-mark-art" focusable="false">
        <path
          d="M7.6 39.4 21.2 10.7c1.1-2.3 4.4-2.3 5.5 0l13.7 28.7"
          fill="none"
          stroke="#D9C8FF"
          strokeWidth="2.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M15.5 39.4 22.5 24c.6-1.4 2.5-1.4 3.1 0l7.1 15.4"
          fill="none"
          stroke="#F7F3FF"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
          opacity=".92"
        />
        <path d="M17.7 31.2h12.6" fill="none" stroke="#B69AF5" strokeWidth="2.2" strokeLinecap="round" />
        <path d="M24 31.2v8.2" fill="none" stroke="#D9C8FF" strokeWidth="1.6" strokeLinecap="round" opacity=".82" />
      </svg>
    </span>
  );
}
