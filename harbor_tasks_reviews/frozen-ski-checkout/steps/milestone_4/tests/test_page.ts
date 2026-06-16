import { Paginator } from '/app/utils/Paginator.js';

function test_total_pages_uses_ceiling(): void {
  const items = Array.from({ length: 10 }, (_, i) => i + 1);
  const p = new Paginator(items, 3);
  const result = p.getPage(1);
  if (result.totalPages !== 4) {
    throw new Error(`Expected totalPages=4 for 10 items with pageSize=3, got ${result.totalPages}`);
  }
}

function test_has_next_false_on_last_page(): void {
  const items = Array.from({ length: 10 }, (_, i) => i + 1);
  const p = new Paginator(items, 3);
  const lastPage = p.getPage(4);
  if (lastPage.hasNext !== false) {
    throw new Error(`Expected hasNext=false on last page (page 4 of 4), got ${lastPage.hasNext}`);
  }
}

function test_has_next_true_before_last_page(): void {
  const items = Array.from({ length: 10 }, (_, i) => i + 1);
  const p = new Paginator(items, 3);
  const page = p.getPage(3);
  if (page.hasNext !== true) {
    throw new Error(`Expected hasNext=true on page 3 of 4, got ${page.hasNext}`);
  }
}

function test_last_page_contains_remaining_items(): void {
  const items = Array.from({ length: 10 }, (_, i) => i + 1);
  const p = new Paginator(items, 3);
  const lastPage = p.getPage(4);
  if (lastPage.items.length !== 1 || lastPage.items[0] !== 10) {
    throw new Error(`Expected last page to contain [10], got [${lastPage.items.join(',')}]`);
  }
}

const tests = [
  test_total_pages_uses_ceiling,
  test_has_next_false_on_last_page,
  test_has_next_true_before_last_page,
  test_last_page_contains_remaining_items,
];

async function main(): Promise<void> {
  let failed = 0;
  for (const t of tests) {
    try { t(); console.log(`  ✓ ${t.name}`); }
    catch (e: any) { console.error(`  ✗ ${t.name}: ${e.message}`); failed++; }
  }
  if (failed > 0) { console.error(`\n${failed} test(s) failed`); process.exit(1); }
  console.log(`\n${tests.length} test(s) passed`);
}
main();
