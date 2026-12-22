import { useState } from 'react';

export default function PasswordInput({
  value,
  onChange,
  placeholder = 'Enter password',
  defaultType = 'password',
  required = true,
}) {
  const [visible, setVisible] = useState(defaultType !== 'password');
  const currentType = visible ? defaultType === 'password' ? 'text' : defaultType : 'password';

  return (
    <div className="input-group">
      <input
        type={currentType}
        className="form-control"
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        required={required}
      />
      <button
        type="button"
        className="btn btn-outline-secondary"
        onClick={() => setVisible((v) => !v)}
        aria-label={visible ? 'Hide password' : 'Show password'}
      >
        <i className={`bi ${visible ? 'bi-eye-slash' : 'bi-eye'}`} />
      </button>
    </div>
  );
}
