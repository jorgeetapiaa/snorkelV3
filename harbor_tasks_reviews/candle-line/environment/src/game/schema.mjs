export function actionSchema() {
  return {
    samplers: {
      type: "array",
      max_items: 2,
      items: "market lot ids",
    },
    purchases: {
      type: "array",
      max_items: 5,
      items: {
        lot_id: "market lot id",
        units: "integer quantity to buy",
      },
    },
    productions: {
      type: "array",
      max_items: 2,
      items: {
        candle_id: "catalog candle id",
        size: "small|medium|large",
        wax_lot_id: "inventory wax lot id",
        fragrance: [{ lot_id: "inventory scent lot id", units: "integer quantity" }],
      },
    },
  };
}
