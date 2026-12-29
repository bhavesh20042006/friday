import React from 'react';
import { FilterType } from '../types';

interface FilterBarProps {
  current: FilterType;
  setFilter: (filter: FilterType) => void;
  onClear: () => void;
  count: number;
}

export const FilterBar: React.FC<FilterBarProps> = ({ current, setFilter, onClear, count }) => {
  return (
    <div style={{ 
      display: 'flex', 
      justifyContent: 'space-between', 
      alignItems: 'center',
      marginBottom: '1.5rem',
      paddingBottom: '1rem',
      borderBottom: '1px solid rgba(255,255,255,0.05)'
    }}>
      <div style={{ display: 'flex', gap: '0.5rem' }}>
        {(['all', 'pending', 'done'] as FilterType[]).map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`filter-btn ${current === f ? 'active' : ''}`}
            style={{ textTransform: 'capitalize' }}
          >
            {f}
          </button>
        ))}
      </div>
      
      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
        <span style={{ fontSize: '0.875rem', color: 'var(--text-muted)' }}>{count} habits</span>
        <button 
          onClick={onClear}
          style={{ 
            background: 'transparent', 
            color: 'var(--danger)', 
            fontSize: '0.875rem',
            fontWeight: 500
          }}
        >
          Clear Done
        </button>
      </div>
    </div>
  );
};
