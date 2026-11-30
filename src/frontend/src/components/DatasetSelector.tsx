import { useEffect, useRef, useState } from 'react';

export interface DatasetOption {
  id: string;
  label: string;
  category?: string;
}

export function DatasetSelector({
  datasets,
  value,
  onChange,
  disabled = false,
}: {
  datasets: DatasetOption[];
  value: string;
  onChange: (datasetId: string) => void;
  disabled?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  const selected = datasets.find((d) => d.id === value) ?? datasets[0];

  useEffect(() => {
    if (!open) return;
    function handleOutsideClick(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') setOpen(false);
    }
    document.addEventListener('mousedown', handleOutsideClick);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleOutsideClick);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [open]);

  return (
    <div className="dataset-selector" ref={containerRef} style={{ position: 'relative' }}>
      <button
        type="button"
        className="command-button"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label="Select dataset"
        disabled={disabled || datasets.length === 0}
        onClick={() => setOpen((prev) => !prev)}
      >
        <span>{selected ? selected.label : 'No dataset'}</span>
        <span aria-hidden="true" style={{ marginLeft: '0.4rem' }}>
          ▾
        </span>
      </button>

      {open && (
        <ul
          role="listbox"
          aria-label="Available datasets"
          style={{
            position: 'absolute',
            top: '100%',
            left: 0,
            marginTop: '0.25rem',
            minWidth: '14rem',
            zIndex: 50,
            listStyle: 'none',
            padding: '0.25rem',
            background: 'var(--surface-elevated, #1e2430)',
            border: '1px solid var(--border-subtle, #334155)',
            borderRadius: '0.375rem',
            boxShadow: '0 8px 24px rgba(0, 0, 0, 0.35)',
          }}
        >
          {datasets.map((dataset) => {
            const isSelected = dataset.id === value;
            return (
              <li
                key={dataset.id}
                role="option"
                aria-selected={isSelected}
                onClick={() => {
                  onChange(dataset.id);
                  setOpen(false);
                }}
                style={{
                  padding: '0.45rem 0.65rem',
                  cursor: 'pointer',
                  borderRadius: '0.25rem',
                  background: isSelected
                    ? 'var(--accent-subtle, rgba(56, 189, 248, 0.16))'
                    : 'transparent',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: '0.5rem',
                }}
              >
                <span>{dataset.label}</span>
                {dataset.category && (
                  <span style={{ opacity: 0.7, fontSize: '0.75rem' }}>{dataset.category}</span>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
