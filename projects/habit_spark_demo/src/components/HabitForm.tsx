import React, { useState } from 'react';
import { Plus } from 'lucide-react';

interface HabitFormProps {
  onAdd: (name: string) => void;
}

export const HabitForm: React.FC<HabitFormProps> = ({ onAdd }) => {
  const [name, setName] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (name.trim()) {
      onAdd(name.trim());
      setName('');
    }
  };

  return (
    <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '0.75rem', marginBottom: '2rem' }}>
      <input
        type="text"
        value={name}
        onChange={(e) => setName(e.target.value)}
        placeholder="Enter a new habit..."
        style={{
          flex: 1,
          background: 'var(--bg-input)',
          border: 'none',
          borderRadius: '0.5rem',
          padding: '0.75rem 1rem',
          color: 'var(--text-main)',
          outline: 'none'
        }}
      />
      <button type="submit" className="btn-primary" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
        <Plus size={20} />
        <span>Add</span>
      </button>
    </form>
  );
};
