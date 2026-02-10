const express = require('express');
const Task = require('./models/task');

const app = express();
const port = process.env.PORT || 3000;

// Middleware for parsing JSON
app.use(express.json());

// In-memory storage for tasks
let tasks = [];
let nextId = 1;

// GET /tasks - list all tasks
app.get('/tasks', (req, res) => {
  res.json(tasks);
});

// GET /tasks/:id - get a specific task
app.get('/tasks/:id', (req, res) => {
  const id = parseInt(req.params.id, 10);
  const task = tasks.find(t => t.id === id);
  if (!task) {
    return res.status(404).json({ error: 'Task not found' });
  }
  res.json(task);
});

// POST /tasks - create a new task
app.post('/tasks', (req, res) => {
  const { title, description, status } = req.body;
  
  // Validate input
  const errors = Task.validate({ title, description, status });
  if (errors.length > 0) {
    return res.status(400).json({ errors });
  }

  const taskData = {
    id: nextId++,
    title: title.trim(),
    description: description ? description.trim() : '',
    status: status && Task.allowedStatuses().includes(status) ? status : 'Todo'
  };

  const newTask = new Task(taskData);
  tasks.push(newTask);
  res.status(201).json(newTask);
});

// PUT /tasks/:id - update a task
app.put('/tasks/:id', (req, res) => {
  const id = parseInt(req.params.id, 10);
  const taskIndex = tasks.findIndex(t => t.id === id);
  if (taskIndex === -1) {
    return res.status(404).json({ error: 'Task not found' });
  }

  const existingTask = tasks[taskIndex];
  const { title, description, status } = req.body;

  // Validate input; if a field is provided, validate it
  const errors = Task.validate({
    title: title !== undefined ? title : existingTask.title,
    description: description !== undefined ? description : existingTask.description,
    status: status !== undefined ? status : existingTask.status
  });
  if (errors.length > 0) {
    return res.status(400).json({ errors });
  }

  // Update properties
  if (title !== undefined) {
    existingTask.title = title.trim();
  }
  if (description !== undefined) {
    existingTask.description = description.trim();
  }
  if (status !== undefined && Task.allowedStatuses().includes(status)) {
    existingTask.status = status;
  }

  tasks[taskIndex] = existingTask;
  res.json(existingTask);
});

// DELETE /tasks/:id - delete a task
app.delete('/tasks/:id', (req, res) => {
  const id = parseInt(req.params.id, 10);
  const taskIndex = tasks.findIndex(t => t.id === id);
  if (taskIndex === -1) {
    return res.status(404).json({ error: 'Task not found' });
  }
  
  tasks.splice(taskIndex, 1);
  res.json({ message: 'Task deleted successfully' });
});

// Global error handling middleware
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({ error: 'Internal Server Error' });
});

app.listen(port, () => {
  console.log(`Todo List API is running on http://localhost:${port}`);
});
