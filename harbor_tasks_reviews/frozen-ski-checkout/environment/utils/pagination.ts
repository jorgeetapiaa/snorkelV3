export interface PaginateOptions {
  page: number;
  pageSize: number;
}

export function paginate<T>(items: T[], opts: PaginateOptions): { items: T[]; totalPages: number; hasNext: boolean; hasPrev: boolean } {
  const start = (opts.page - 1) * opts.pageSize;
  const totalPages = Math.ceil(items.length / opts.pageSize);
  return {
    items: items.slice(start, start + opts.pageSize),
    totalPages,
    hasNext: opts.page < totalPages,
    hasPrev: opts.page > 1,
  };
}
