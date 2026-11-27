/**
 * Books Management JavaScript.
 */

function openAddBookModal() {
  const form = document.getElementById("addBookForm");
  if (form) form.reset();
  openModal("addBookModal");
}

function openEditBookModal(bookId) {
  fetch(`/books/${bookId}`)
    .then((res) => res.json())
    .then((data) => {
      if (data.success && data.book) {
        const b = data.book;
        const form = document.getElementById("editBookForm");
        form.action = `/books/${bookId}/edit`;

        document.getElementById("edit_title").value = b.title || "";
        document.getElementById("edit_author").value = b.author || "";
        document.getElementById("edit_category").value = b.category || "";
        document.getElementById("edit_isbn").value = b.isbn || "";
        document.getElementById("edit_publisher").value = b.publisher || "";
        document.getElementById("edit_year").value = b.publication_year || "";
        document.getElementById("edit_copies").value = b.total_copies || 1;

        // Display current stock note
        const note = document.getElementById("edit_stock_note");
        if (note) {
          const issued = (b.total_copies || 0) - (b.available_copies || 0);
          note.innerText = `Currently ${issued} copy/copies are issued to students. Total copies cannot be less than ${issued}.`;
        }

        openModal("editBookModal");
      } else {
        alert("Could not load book details: " + (data.message || "Unknown error"));
      }
    })
    .catch((err) => {
      console.error(err);
      alert("Error loading book details.");
    });
}

function openDeleteBookModal(bookId, bookTitle, issuedCount) {
  if (issuedCount > 0) {
    alert(
      `Cannot delete "${bookTitle}" because ${issuedCount} copy/copies are currently issued. All copies must be returned first.`
    );
    return;
  }

  const form = document.getElementById("deleteBookForm");
  form.action = `/books/${bookId}/delete`;
  document.getElementById("deleteBookTitle").innerText = bookTitle;
  openModal("deleteBookModal");
}
