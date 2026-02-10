import { useState, useEffect } from 'react';
import { Trash2, Edit, Save } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface Task {
  id: number;
  title: string;
  description?: string | null;
  status: 'todo' | 'in-progress' | 'done';
}

function App() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [newTitle, setNewTitle] = useState('');
  const [newDescription, setNewDescription] = useState('');
  const [newStatus, setNewStatus] = useState<'todo' | 'in-progress' | 'done'>('todo');
  const [error, setError] = useState<string | null>(null);
  const [editingTaskId, setEditingTaskId] = useState<number | null>(null);
  const [editingTitle, setEditingTitle] = useState('');
  const [editingDescription, setEditingDescription] = useState('');
  const [editingStatus, setEditingStatus] = useState<'todo' | 'in-progress' | 'done'>('todo');

  const fetchTasks = async () => {
    try {
      const response = await fetch(`${API_URL}/tasks`);
      if (!response.ok) throw new Error('Failed to fetch tasks');
      const data = await response.json();
      setTasks(data);
      setError(null);
    } catch (err) {
      setError('Failed to load tasks. Is the backend running?');
    }
  };

  useEffect(() => {
    fetchTasks();
  }, []);

  const createTask = async () => {
    if (!newTitle.trim()) return;
    try {
      const response = await fetch(`${API_URL}/tasks`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: newTitle, description: newDescription, status: newStatus }),
      });
      if (!response.ok) throw new Error('Failed to create task');
      setNewTitle('');
      setNewDescription('');
      setNewStatus('todo');
      fetchTasks();
    } catch (err) {
      setError('Failed to create task');
    }
  };

  const deleteTask = async (id: number) => {
    try {
      const response = await fetch(`${API_URL}/tasks/${id}`, { method: 'DELETE' });
      if (!response.ok) throw new Error('Failed to delete task');
      fetchTasks();
    } catch (err) {
      setError('Failed to delete task');
    }
  };

  const startEditing = (task: Task) => {
    setEditingTaskId(task.id);
    setEditingTitle(task.title);
    setEditingDescription(task.description || '');
    setEditingStatus(task.status);
  };

  const updateTask = async (id: number) => {
    try {
      const response = await fetch(`${API_URL}/tasks/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: editingTitle, description: editingDescription, status: editingStatus }),
      });
      if (!response.ok) throw new Error('Failed to update task');
      setEditingTaskId(null);
      fetchTasks();
    } catch (err) {
      setError('Failed to update task');
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <Card>
        <CardHeader>
          <CardTitle className="text-2xl">Task Manager</CardTitle>
        </CardHeader>
        <CardContent>
          {error && (
            <div className="bg-red-100 text-red-700 p-2 mb-4 rounded">
              {error}
              <button onClick={() => setError(null)} className="float-right">X</button>
            </div>
          )}
          {/* New Task Form */}
          <div className="mb-6">
            <h3 className="text-lg font-semibold mb-2">Create New Task</h3>
            <div className="flex flex-col gap-2">
              <Input
                placeholder="Title"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
              />
              <Input
                placeholder="Description"
                value={newDescription}
                onChange={(e) => setNewDescription(e.target.value)}
              />
              <select
                value={newStatus}
                onChange={(e) => setNewStatus(e.target.value as 'todo' | 'in-progress' | 'done')}
                className="border p-2 rounded"
              >
                <option value="todo">Todo</option>
                <option value="in-progress">In-Progress</option>
                <option value="done">Done</option>
              </select>
              <Button onClick={createTask}>Add Task</Button>
            </div>
          </div>
          
          {/* Tasks List */}
          <div>
            <h3 className="text-lg font-semibold mb-2">Tasks</h3>
            {tasks.length === 0 ? (
              <p className="text-gray-500">No tasks available.</p>
            ) : (
              <ul className="space-y-4">
                {tasks.map((task) => (
                  <li key={task.id} className="border p-4 rounded flex justify-between items-center">
                    {editingTaskId === task.id ? (
                      <div className="flex-1 space-y-2">
                        <Input
                          value={editingTitle}
                          onChange={(e) => setEditingTitle(e.target.value)}
                        />
                        <Input
                          value={editingDescription}
                          onChange={(e) => setEditingDescription(e.target.value)}
                        />
                        <select
                          value={editingStatus}
                          onChange={(e) => setEditingStatus(e.target.value as 'todo' | 'in-progress' | 'done')}
                          className="border p-2 rounded"
                        >
                          <option value="todo">Todo</option>
                          <option value="in-progress">In-Progress</option>
                          <option value="done">Done</option>
                        </select>
                      </div>
                    ) : (
                      <div className="flex-1">
                        <p className="font-medium">{task.title}</p>
                        {task.description && <p className="text-sm text-gray-600">{task.description}</p>}
                        <p className="text-xs text-gray-500">Status: {task.status}</p>
                      </div>
                    )}
                    <div className="flex items-center gap-2">
                      {editingTaskId === task.id ? (
                        <Button onClick={() => updateTask(task.id)} size="icon">
                          <Save className="h-4 w-4" />
                        </Button>
                      ) : (
                        <Button onClick={() => startEditing(task)} size="icon">
                          <Edit className="h-4 w-4" />
                        </Button>
                      )}
                      <Button onClick={() => deleteTask(task.id)} variant="destructive" size="icon">
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default App;
