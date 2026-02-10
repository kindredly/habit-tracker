class Task {
  constructor({ id, title, description = '', status = 'Todo' }) {
    this.id = id;
    this.title = title;
    this.description = description;
    this.status = status;
  }

  static allowedStatuses() {
    return ['Todo', 'In-progress', 'Done'];
  }

  static validate(taskData) {
    const errors = [];
    if (!taskData.title || typeof taskData.title !== 'string' || taskData.title.trim() === '') {
      errors.push('Title is required and must be a non-empty string.');
    }
    if (taskData.description && typeof taskData.description !== 'string') {
      errors.push('Description must be a string.');
    }
    if (taskData.status && !Task.allowedStatuses().includes(taskData.status)) {
      errors.push(`Status must be one of: ${Task.allowedStatuses().join(', ')}.`);
    }
    return errors;
  }
}

module.exports = Task;
