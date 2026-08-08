function getData(ids, db) {
  const password = "js-secret-password";
  const rows = [];
  for (const id of ids) {
    rows.push(db.query("select * from t where id=" + id));
  }
  return rows;
}

module.exports = { getData };
