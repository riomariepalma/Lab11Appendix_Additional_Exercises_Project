# Appendix E – Additional Exercises

A Flask + SQLite project containing the three activities shown in the appendix:
1. Course Enrollment Tracker
2. Attendance Recording System
3. Profile Management with Image Upload

## Requirements
- Python 3.10 or newer
- Visual Studio Code
- Internet connection only for the initial Flask installation

## Run in VS Code (Windows PowerShell)

1. Extract the ZIP file.
2. Open the extracted `Appendix_Additional_Exercises_Project` folder in VS Code.
3. Open **Terminal → New Terminal**.
4. Create a virtual environment:

   ```powershell
   python -m venv venv
   ```

5. Activate it:

   ```powershell
   .\venv\Scripts\Activate
   ```

   If PowerShell blocks activation, use:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\venv\Scripts\Activate
   ```

6. Install Flask:

   ```powershell
   pip install -r requirements.txt
   ```

7. Start the application:

   ```powershell
   python app.py
   ```

8. Open the local address shown in the terminal, usually:

   `http://127.0.0.1:5000`

Keep the terminal running while using the website. Press `Ctrl + C` to stop it.

## Included sample data
The database is created automatically the first time the app runs. It includes:
- 10 sample students
- 5 courses
- 15 sample course enrollments
- One demo profile

The attendance table starts empty so you can demonstrate adding records yourself.

## Features to demonstrate

### 1. Course Enrollment Tracker
- Add an enrollment by choosing a student and course.
- The database prevents the same student from enrolling in the same course twice.
- View the courses a student is enrolled in through the enrollment table.
- Open a course's student list using **View students**.

### 2. Attendance Recording System
- Select a student, date, and Present/Absent status.
- Save attendance.
- Filter records by student and/or date.
- Saving the same student/date again updates that record rather than creating a duplicate.

### 3. Profile Management with Image Upload
- Change the demo profile's display name.
- Upload a JPG, JPEG, or PNG image (maximum 3 MB).
- The filename is secured and the uploaded image is stored in `static/uploads`.

## Database
SQLite database: `school.db`

Tables:
- `students`
- `courses`
- `enrollments`
- `attendance`
- `users`

To reset the sample database, stop the app and delete `school.db`. Start `python app.py` again to recreate it.

## Notes
- The profile page uses one demo user and does not implement account registration or authentication. This keeps the appendix exercise straightforward to run and demonstrate.
- Do not upload private or sensitive photos when demonstrating the app.
