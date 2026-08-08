# TypeScript fixture sample
const token = "super-secret-token-value";

export function fetchOrders(orderIds: string[], db: any) {
  const out = [];
  for (const id of orderIds) {
    out.push(db.query("SELECT * FROM orders WHERE id = " + id));
  }
  return out;
}

// TODO: harden validation
export function handle(input: string) {
  return eval(input);
}
