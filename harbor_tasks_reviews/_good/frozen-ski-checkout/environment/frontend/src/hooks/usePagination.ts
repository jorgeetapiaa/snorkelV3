import { useState, useCallback } from 'react';

export function usePagination(initialPage = 1, initialPageSize = 20) {
  const [page, setPage] = useState(initialPage);
  const [pageSize, setPageSize] = useState(initialPageSize);
  const [totalPages, setTotalPages] = useState(0);

  const nextPage = useCallback(() => setPage((p) => Math.min(p + 1, totalPages)), [totalPages]);
  const prevPage = useCallback(() => setPage((p) => Math.max(p - 1, 1)), []);
  const goToPage = useCallback((n: number) => setPage(Math.max(1, Math.min(n, totalPages))), [totalPages]);

  return { page, pageSize, totalPages, setTotalPages, setPageSize, nextPage, prevPage, goToPage, hasNext: page < totalPages, hasPrev: page > 1 };
}
