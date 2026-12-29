import React, { useState, useEffect, useMemo } from 'react';
import { Sparkles } from 'lucide-react';
import { Habit, FilterType } from './types';
import { HabitForm } from './components/HabitForm';
import { HabitItem } from './components/HabitItem';
import { FilterBar } from './components/FilterBar';

const STORAGE_KEY = 'habit_spark_data';

const App: React.FC = () => {
  const [habits, setHabits] = useState<Habit[]>(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    return saved ? JSON.parse(saved) : [];
  });
  const [filter, setFilter] = useState<FilterType>('all');

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(habits));
  }, [habits]);

  const addHabit = (name: string) => {
    const newHabit: Habit = {
      id: crypto.randomUUID(),
      name,
      completed: false,
      streak: 0,
      lastCompletedDate: null,
      createdAt: Date.now(),
    };
    setHabits([newHabit, ...habits]);
  };

  const toggleHabit = (id: string) => {
    const today = new Date().toISOString().split('T')[0];
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    const yesterdayStr = yesterday.toISOString().split('T')[0];

    setHabits(habits.map(h => {
      if (h.id !== id) return h;

      const isChecking = !h.completed;
      let newStreak = h.streak;

      if (isChecking) {
        // Logic for streak increment
        if (h.lastCompletedDate === yesterdayStr) {
          newStreak += 1;
        } else if (h.lastCompletedDate !== today) {
          newStreak = 1;
        }
        return { ...h, completed: true, streak: newStreak, lastCompletedDate: today };
      } else {
        // Unchecking logic: we don't necessarily reset streak immediately 
        // but we mark as not completed for today
        return { ...h, completed: false };
      }
    }));
  };

  const deleteHabit = (id: string) => {
    setHabits(habits.filter(h => h.id !== id));
  };

  const clearCompleted = () => {
    setHabits(habits.filter(h => !h.completed));
  };

  const filteredHabits = useMemo(() => {
    switch (filter) {
      case 'done': return habits.filter(h => h.completed);
      case 'pending': return habits.filter(h => !h.completed);
      default: return habits;
    }
  }, [habits, filter]);

  const completionRate = useMemo(() => {
    if (habits.length === 0) return 0;
    const done = habits.filter(h => h.completed).length;
    return Math.round((done / habits.length) * 100);
  }, [habits]);

  return (
    <div className="container">
      <header style={{ marginBottom: '2.5rem', textAlign: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
          <Sparkles size={32} color="var(--primary)" />
          <h1 style={{ fontSize: '2.25rem', fontWeight: 800, letterSpacing: '-0.025em' }}>
            Habit<span style={{ color: 'var(--primary)' }}>Spark</span>
          </h1>
        </div>
        <p style={{ color: 'var(--text-muted)' }}>Fuel your consistency, one spark at a time.</p>
      </header>

      <div className="glass-card" style={{ marginBottom: '2rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: '1rem' }}>
          <div>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Daily Progress</h2>
            <p style={{ fontSize: '0.875rem', color: 'var(--text-muted)' }}>You've completed {completionRate}% of your goals today</p>
          </div>
          <span style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--primary)' }}>{completionRate}%</span>
        </div>
        <div style={{ width: '100%', height: '8px', background: 'var(--bg-input)', borderRadius: '4px', overflow: 'hidden' }}>
          <div 
            style={{ 
              width: `${completionRate}%`, 
              height: '100%', 
              background: 'linear-gradient(90deg, var(--primary), var(--accent))',
              transition: 'width 0.5s ease-out'
            }} 
          />
        </div>
      </div>

      <HabitForm onAdd={addHabit} />

      <div className="glass-card">
        <FilterBar 
          current={filter} 
          setFilter={setFilter} 
          onClear={clearCompleted} 
          count={filteredHabits.length} 
        />

        <div style={{ display: 'flex', flexDirection: 'column' }}>
          {filteredHabits.length > 0 ? (
            filteredHabits.map(habit => (
              <HabitItem 
                key={habit.id} 
                habit={habit} 
                onToggle={toggleHabit} 
                onDelete={deleteHabit} 
              />
            ))
          ) : (
            <div style={{ textAlign: 'center', padding: '3rem 0', color: 'var(--text-muted)' }}>
              <p>No habits found. Start by adding one above!</p>
            </div>
          )}
        </div>
      </div>

      <footer style={{ marginTop: '3rem', textAlign: 'center', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
        &copy; {new Date().getFullYear()} Habit Spark Demo • Built with React & TypeScript
      </footer>
    </div>
  );
};

export default App;
