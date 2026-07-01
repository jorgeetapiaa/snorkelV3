export interface Page<T> {
  items: T[];
  page: number;
  pageSize: number;
  totalCount: number;
  totalPages: number;
  hasNext: boolean;
  hasPrev: boolean;
}

export class Paginator<T> {
  private readonly _items: T[];
  private readonly _pageSize: number;

  constructor(items: T[], pageSize: number) {
    this._items = items;
    this._pageSize = pageSize;
  }

  getPage(page: number): Page<T> {
    const totalCount = this._items.length;
    const totalPages = this._pageSize > 0 ? Math.floor(totalCount / this._pageSize) || 1 : 1;
    const start = (page - 1) * this._pageSize;
    return {
      items: this._items.slice(start, start + this._pageSize),
      page,
      pageSize: this._pageSize,
      totalCount,
      totalPages,
      hasNext: page <= totalPages,
      hasPrev: page > 1,
    };
  }
}
