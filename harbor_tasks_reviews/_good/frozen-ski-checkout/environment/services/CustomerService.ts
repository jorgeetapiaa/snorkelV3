import { CustomerRepository } from '../repositories/CustomerRepository.js';
import type { Customer } from '../models/Customer.js';
import type { CustomerId } from '../types/ids.js';

export class CustomerService {
  private repo = new CustomerRepository();
  async getCustomer(id: CustomerId): Promise<Customer> { return this.repo.findById(id); }
}
