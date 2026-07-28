import fs from "node:fs";
import initSqlJs from "sql.js";

const [, , source, destination] = process.argv;
if (!source || !destination) {
  throw new Error("usage: seed-db.mjs SOURCE.sql DESTINATION.db");
}
const SQL = await initSqlJs();
const database = new SQL.Database();
database.run(fs.readFileSync(source, "utf8"));
fs.writeFileSync(destination, Buffer.from(database.export()));
database.close();
