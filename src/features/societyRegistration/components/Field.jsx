export default function Field({ label, name, error, hint, required = false, children }) {
  const errorId = error ? `${name}-error` : undefined;
  const hintId = hint ? `${name}-hint` : undefined;
  return <label className={`reg-field ${error ? 'has-error' : ''}`} htmlFor={name}>
    <span className="reg-field-label">{label}{required && <b aria-hidden="true"> *</b>}</span>
    {children}
    {hint && <small className="reg-field-hint" id={hintId}>{hint}</small>}
    {error && <small className="reg-field-error" id={errorId} role="alert">{error}</small>}
  </label>;
}
