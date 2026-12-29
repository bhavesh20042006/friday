import React from 'react';
import { Check, Trash2, Flame } from 'lucide-react';
import { Habit } from '../types';

interface HabitItemProps {
  habit: Habit;
  onToggle: (id: string) => void;
  onDelete: (id: string) => void;
}

export const HabitItem: React.FC<HabitItemProps> = ({ habit, onToggle, onDelete }) => {
  return (
    <div className={`habit-item ${habit.completed ? 'completed' : ''}`}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flex: 1 }}>
        <button 
          onClick={() => onToggle(habit.id)}
          className={`checkbox-custom ${habit.completed ? 'checked' : ''}`}
        >
          {habit.completed && <Check size={16} color="white" strokeWidth={3} />}
        </button>
        
        <div style={{ display: 'flex', flexDirection: 'column' }}>
          <span className="habit-name" style={{ fontWeight: 500 }}>{habit.name}</span>
          <div style={{ display: 'flex', alignItems: 'center', marginTop: '0.25rem' }}>
             <div className="streak-badge">
                <Flame size={14} fill="currentColor" />
                {habit.streak} day streak
             </div>
          </div>
        </div>
      </div>

      <button 
        onClick={() => onDelete(habit.id)}
        style={{ background: 'transparent', color: 'var(--text-muted)', padding: '0.5rem' }}
        onMouseEnter={(e) => (e.currentTarget.style.color = 'var(--danger)')}
        onMouseLeave={(e) => (e.currentTarget.style.color = 'var(--text-muted)')}
      >
        <Trash2 size={18} />
      </button>
    </div>
  );
};
