/**
 * Students Management JavaScript.
 */

function openAddStudentModal() {
  const form = document.getElementById("addStudentForm");
  if (form) form.reset();
  openModal("addStudentModal");
}

function openEditStudentModal(studentId) {
  fetch(`/students/${studentId}`)
    .then((res) => res.json())
    .then((data) => {
      if (data.success && data.student) {
        const s = data.student;
        const form = document.getElementById("editStudentForm");
        form.action = `/students/${studentId}/edit`;

        document.getElementById("edit_student_name").value = s.student_name || "";
        document.getElementById("edit_roll_no").value = s.roll_no || "";
        document.getElementById("edit_mobile").value = s.mobile || "";
        document.getElementById("edit_email").value = s.email || "";

        openModal("editStudentModal");
      } else {
        alert("Could not load student details: " + (data.message || "Unknown error"));
      }
    })
    .catch((err) => {
      console.error(err);
      alert("Error loading student details.");
    });
}

function openDeleteStudentModal(studentId, studentName) {
  const form = document.getElementById("deleteStudentForm");
  form.action = `/students/${studentId}/delete`;
  document.getElementById("deleteStudentName").innerText = studentName;
  openModal("deleteStudentModal");
}
