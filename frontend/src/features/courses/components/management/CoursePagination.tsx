
interface CoursePaginationPorps {
    currentPage: number;
    totalPages: number;
    totalItems:number;
    itemsPerPage: number;
    onPageChange: (page: number) => void;
}

export default function CoursePagination({
  currentPage,
  totalPages,
  totalItems,
  itemsPerPage,
  onPageChange,
}: CoursePaginationPorps) {
  const start = totalItems === 0 ? 0 : (currentPage - 1) * itemsPerPage + 1;
  const end = Math.min(currentPage * itemsPerPage, totalItems);

  return (
    <div className="courses-pagination">
      <p className="courses-pagination__info">
        Affichage de <strong>{start}</strong> à <strong>{end}</strong> sur{" "}
        <strong>{totalItems}</strong> cours
      </p>

      <div className="courses-pagination__controls">
        <button
          type="button"
          onClick={() => onPageChange(currentPage - 1)}
          disabled={currentPage === 1}
        >
          ‹
        </button>

        {Array.from({ length: totalPages }).map((_, index) => {
          const page = index + 1;

          return (
            <button
              key={page}
              type="button"
              className={page === currentPage ? "is-active" : ""}
              onClick={() => onPageChange(page)}
            >
              {page}
            </button>
          );
        })}

        <button
          type="button"
          onClick={() => onPageChange(currentPage + 1)}
          disabled={currentPage === totalPages}
        >
          ›
        </button>
      </div>
    </div>
  );
}
