import type { ApiResponse } from './ApiResponse.js';
import type { PaginatedResult } from './PaginatedResult.js';

export interface ApiListResponse<T> extends ApiResponse<T[]> {
  pagination: Omit<PaginatedResult<T>, 'items'>;
}
