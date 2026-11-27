/**
 * Issues and Returns JavaScript.
 */

document.addEventListener("DOMContentLoaded", () => {
  // Book selection dynamic stock checker
  const bookSelect = document.getElementById("issueBookSelect");
  const stockPreview = document.getElementById("bookStockPreview");
  const submitBtn = document.getElementById("issueSubmitBtn");

  if (bookSelect && stockPreview) {
    function updateStockInfo() {
      const selectedOption = bookSelect.options[bookSelect.selectedIndex];
      if (!selectedOption || !selectedOption.value) {
        stockPreview.innerHTML = '<span class="text-muted">Select a book to inspect stock status.</span>';
        if (submitBtn) submitBtn.disabled = true;
        return;
      }

      const available = parseInt(selectedOption.getAttribute("data-available") || "0", 10);
      const total = parseInt(selectedOption.getAttribute("data-total") || "0", 10);

      if (available <= 0) {
        stockPreview.innerHTML = `
          <div class="alert alert-danger" style="margin: 0; padding: 8px 12px;">
            <strong>Out of Stock!</strong> All ${total} copies are currently issued. You cannot issue this title right now.
          </div>
        `;
        if (submitBtn) submitBtn.disabled = true;
      } else {
        stockPreview.innerHTML = `
          <div class="alert alert-success" style="margin: 0; padding: 8px 12px;">
            <strong>In Stock!</strong> ${available} of ${total} copies available for checkout.
          </div>
        `;
        if (submitBtn) submitBtn.disabled = false;
      }
    }

    bookSelect.addEventListener("change", updateStockInfo);
    // Initial check
    updateStockInfo();
  }
});

function openReturnModal(issueId, bookTitle, studentName) {
  const form = document.getElementById("returnBookForm");
  form.action = `/return/${issueId}`;

  const titleEl = document.getElementById("returnModalBookTitle");
  const studentEl = document.getElementById("returnModalStudent");
  if (titleEl) titleEl.innerText = bookTitle;
  if (studentEl) studentEl.innerText = studentName;

  openModal("returnModal");
}
