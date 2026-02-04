import { useState, useEffect } from 'react';
import { Plus, Check, X, Trash2, BarChart3, Flame } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Checkbox } from '@/components/ui/checkbox';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface Habit {
  id: number;
  name: string;
  description: string | null;
  frequency: string;
  created_at: string;
  archived: boolean;
  current_streak: number;
}

interface Checkin {
  id: number;
  habit_id: number;
  date: string;
  completed: boolean;
  notes: string | null;
}

interface HabitStats {
  habit_id: number;
  habit_name: string;
  total_checkins: number;
  completed_checkins: number;
  completion_rate: number;
  current_streak: number;
  longest_streak: number;
}

function App() {
  const [habits, setHabits] = useState<Habit[]>([]);
  const [checkins, setCheckins] = useState<Checkin[]>([]);
  const [newHabitName, setNewHabitName] = useState('');
  const [selectedHabit, setSelectedHabit] = useState<Habit | null>(null);
  const [stats, setStats] = useState<HabitStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const today = new Date().toISOString().split('T')[0];

  useEffect(() => {
    fetchHabits();
    fetchTodayCheckins();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const fetchHabits = async () => {
    try {
      const response = await fetch(`${API_URL}/habits`);
      if (!response.ok) throw new Error('Failed to fetch habits');
      const data = await response.json();
      setHabits(data);
      setError(null);
    } catch {
      setError('Failed to load habits. Is the backend running?');
    }finally {
      setLoading(false);
    }
  };

  const fetchTodayCheckins = async () => {
    try {
      const response = await fetch(`${API_URL}/checkins?start_date=${today}&end_date=${today}`);
      if (!response.ok) throw new Error('Failed to fetch checkins');
      const data = await response.json();
      setCheckins(data);
    } catch (err) {
      console.error('Failed to fetch checkins:', err);
    }
  };

  const fetchStats = async (habitId: number) => {
    try {
      const response = await fetch(`${API_URL}/habits/${habitId}/stats`);
      if (!response.ok) throw new Error('Failed to fetch stats');
      const data = await response.json();
      setStats(data);
    } catch (err) {
      console.error('Failed to fetch stats:', err);
    }
  };

  const createHabit = async () => {
    if (!newHabitName.trim()) return;
    
    try {
      const response = await fetch(`${API_URL}/habits`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newHabitName }),
      });
      if (!response.ok) throw new Error('Failed to create habit');
      setNewHabitName('');
      fetchHabits();
    } catch {
      setError('Failed to create habit');
    }
  };

  const deleteHabit = async (habitId: number) => {
    try {
      const response = await fetch(`${API_URL}/habits/${habitId}`, {
        method: 'DELETE',
      });
      if (!response.ok) throw new Error('Failed to delete habit');
      fetchHabits();
      if (selectedHabit?.id === habitId) {
        setSelectedHabit(null);
        setStats(null);
      }
    } catch {
      setError('Failed to delete habit');
    }
  };

  const toggleCheckin = async (habitId: number) => {
    const existingCheckin = checkins.find(c => c.habit_id === habitId && c.date === today);
    
    try {
      if (existingCheckin) {
        // Toggle completion status
        await fetch(`${API_URL}/checkins`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            habit_id: habitId,
            date: today,
            completed: !existingCheckin.completed,
          }),
        });
      } else {
        // Create new checkin
        await fetch(`${API_URL}/checkins`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            habit_id: habitId,
            date: today,
            completed: true,
          }),
        });
      }
      fetchTodayCheckins();
      fetchHabits(); // Refresh streaks
      if (selectedHabit?.id === habitId) {
        fetchStats(habitId);
      }
    } catch {
      setError('Failed to update checkin');
    }
  };

  const isCheckedToday = (habitId: number) => {
    const checkin = checkins.find(c => c.habit_id === habitId && c.date === today);
    return checkin?.completed ?? false;
  };

  const selectHabit = (habit: Habit) => {
    setSelectedHabit(habit);
    fetchStats(habit.id);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <p className="text-gray-500">Loading...</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-4xl mx-auto p-6">
        <header className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Habit Tracker</h1>
          <p className="text-gray-500 mt-1">Build better habits, one day at a time</p>
        </header>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-6">
            {error}
            <button onClick={() => setError(null)} className="float-right">
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Habits List */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Check className="h-5 w-5" />
                Today's Habits
              </CardTitle>
            </CardHeader>
            <CardContent>
              {/* Add new habit */}
              <div className="flex gap-2 mb-4">
                <Input
                  placeholder="New habit name..."
                  value={newHabitName}
                  onChange={(e) => setNewHabitName(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && createHabit()}
                />
                <Button onClick={createHabit} size="icon">
                  <Plus className="h-4 w-4" />
                </Button>
              </div>

              {/* Habits list */}
              {habits.length === 0 ? (
                <p className="text-gray-500 text-center py-8">
                  No habits yet. Add one above!
                </p>
              ) : (
                <ul className="space-y-2">
                  {habits.map((habit) => (
                    <li
                      key={habit.id}
                      className={`flex items-center gap-3 p-3 rounded-lg border cursor-pointer transition-colors ${
                        selectedHabit?.id === habit.id
                          ? 'border-blue-500 bg-blue-50'
                          : 'border-gray-200 hover:bg-gray-50'
                      }`}
                      onClick={() => selectHabit(habit)}
                    >
                      <Checkbox
                        checked={isCheckedToday(habit.id)}
                        onCheckedChange={() => toggleCheckin(habit.id)}
                        onClick={(e) => e.stopPropagation()}
                      />
                      <div className="flex-1">
                        <p className={`font-medium ${isCheckedToday(habit.id) ? 'line-through text-gray-400' : ''}`}>
                          {habit.name}
                        </p>
                        {habit.current_streak > 0 && (
                          <p className="text-sm text-orange-500 flex items-center gap-1">
                            <Flame className="h-3 w-3" />
                            {habit.current_streak} day streak
                          </p>
                        )}
                      </div>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={(e) => {
                          e.stopPropagation();
                          deleteHabit(habit.id);
                        }}
                      >
                        <Trash2 className="h-4 w-4 text-gray-400 hover:text-red-500" />
                      </Button>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>

          {/* Stats Panel */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <BarChart3 className="h-5 w-5" />
                Statistics
              </CardTitle>
            </CardHeader>
            <CardContent>
              {selectedHabit && stats ? (
                <div className="space-y-4">
                  <h3 className="font-semibold text-lg">{stats.habit_name}</h3>
                  
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-gray-50 p-4 rounded-lg">
                      <p className="text-sm text-gray-500">Current Streak</p>
                      <p className="text-2xl font-bold text-orange-500 flex items-center gap-1">
                        <Flame className="h-5 w-5" />
                        {stats.current_streak}
                      </p>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg">
                      <p className="text-sm text-gray-500">Longest Streak</p>
                      <p className="text-2xl font-bold text-blue-500">{stats.longest_streak}</p>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg">
                      <p className="text-sm text-gray-500">Completion Rate</p>
                      <p className="text-2xl font-bold text-green-500">{stats.completion_rate}%</p>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg">
                      <p className="text-sm text-gray-500">Total Check-ins</p>
                      <p className="text-2xl font-bold text-gray-700">{stats.total_checkins}</p>
                    </div>
                  </div>
                </div>
              ) : (
                <p className="text-gray-500 text-center py-8">
                  Select a habit to view statistics
                </p>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Progress Summary */}
        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Today's Progress</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-4">
              <div className="flex-1 bg-gray-200 rounded-full h-4">
                <div
                  className="bg-green-500 h-4 rounded-full transition-all"
                  style={{
                    width: `${habits.length > 0 ? (checkins.filter(c => c.completed).length / habits.length) * 100 : 0}%`,
                  }}
                />
              </div>
              <span className="text-sm font-medium text-gray-600">
                {checkins.filter(c => c.completed).length} / {habits.length} completed
              </span>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default App;
