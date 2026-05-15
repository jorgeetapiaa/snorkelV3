export async function loadWidget() {
  const charts = await import('@scope/charts');
  return import('dayjs').then((dayjs) => ({ charts, dayjs }));
}
