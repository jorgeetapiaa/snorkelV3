import { AppError } from './AppError.js';

export class BusinessRuleError extends AppError {
  constructor(message: string) {
    super(422, message, 'BUSINESS_RULE_VIOLATION');
  }
}
