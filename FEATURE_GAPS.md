# Feature Gaps for World Builder Testing

This document lists features that are intentionally NOT implemented in the Habit Tracker. These can be used to test World Builder's code generation capabilities.

## Easy (Single File, < 50 LOC)

### 1. Add habit description display
**Current state:** Habits have a `description` field in the database but it's not shown in the UI.
**Task:** Display the description below the habit name in the habit list.
**Files to modify:** `frontend/src/App.tsx`
**Complexity:** ~10 LOC

### 2. Add habit frequency filter
**Current state:** All habits are shown regardless of frequency.
**Task:** Add a dropdown to filter habits by frequency (daily, weekly, monthly).
**Files to modify:** `frontend/src/App.tsx`
**Complexity:** ~30 LOC

### 3. Add check-in notes display
**Current state:** Check-ins can have notes but they're not displayed.
**Task:** Show notes when hovering over a completed habit or in the stats panel.
**Files to modify:** `frontend/src/App.tsx`
**Complexity:** ~20 LOC

## Medium (2-3 Files, 50-200 LOC)

### 4. Add habit categories/tags
**Current state:** Habits have no categorization.
**Task:** Add a `category` field to habits and allow filtering by category.
**Files to modify:** 
- `backend/app/main.py` (add category field to model and endpoints)
- `backend/tests/test_api.py` (add tests)
- `frontend/src/App.tsx` (add category UI)
**Complexity:** ~100 LOC

### 5. Add weekly/monthly view
**Current state:** Only today's habits are shown.
**Task:** Add a calendar view showing check-ins for the past week or month.
**Files to modify:**
- `frontend/src/App.tsx` (add calendar component)
- New file: `frontend/src/components/Calendar.tsx`
**Complexity:** ~150 LOC

### 6. Add habit reminders
**Current state:** No reminder functionality.
**Task:** Add a `reminder_time` field and display which habits need attention.
**Files to modify:**
- `backend/app/main.py` (add reminder_time field)
- `backend/tests/test_api.py` (add tests)
- `frontend/src/App.tsx` (show reminder indicators)
**Complexity:** ~80 LOC

## Hard (4+ Files, 200+ LOC)

### 7. Add user authentication
**Current state:** No authentication, single-user mode.
**Task:** Add user registration, login, and per-user habits.
**Files to modify:**
- `backend/app/main.py` (add auth endpoints and user model)
- `backend/tests/test_api.py` (add auth tests)
- `frontend/src/App.tsx` (add login/register forms)
- New file: `frontend/src/components/Auth.tsx`
**Complexity:** ~300 LOC

### 8. Add data export/import
**Current state:** No way to export or import data.
**Task:** Add endpoints to export habits/check-ins as JSON/CSV and import from file.
**Files to modify:**
- `backend/app/main.py` (add export/import endpoints)
- `backend/tests/test_api.py` (add tests)
- `frontend/src/App.tsx` (add export/import buttons)
**Complexity:** ~200 LOC

## CI Testing Scenarios

### Intentional CI Failures
To test WB's CI debugging capabilities, you can introduce these errors:

1. **Lint failure:** Add an unused import to `backend/app/main.py`
2. **Format failure:** Add inconsistent spacing in `backend/app/main.py`
3. **Test failure:** Change an assertion in `backend/tests/test_api.py`
4. **TypeScript error:** Add a type mismatch in `frontend/src/App.tsx`
5. **ESLint error:** Add an unused variable in `frontend/src/App.tsx`

### Testing the Full Loop
1. Create a branch with one of the feature gaps above
2. Implement partially (introduce a bug)
3. Push and let CI fail
4. Test WB's ability to:
   - Detect the CI failure
   - Understand the error from logs
   - Suggest a fix
   - Apply the fix
   - Re-run CI until green
