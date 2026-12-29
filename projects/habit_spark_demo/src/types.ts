export interface Habit {
  id: string;
  name: string;
  completed: boolean;
  streak: number;
  lastCompletedDate: string | null; // YYYY-MM-DD
  createdAt: number;
}

export type FilterType = 'all' | 'done' | 'pending';
