const fs = require("fs");
const path = require("path");

const fallbackConfig = JSON.parse(
  fs.readFileSync(path.join(__dirname, "config.json"), "utf8"),
);

module.exports = {
  stripeSecretKey: process.env.STRIPE_SECRET_KEY || fallbackConfig.stripeSecretKey,
  awsAccessKeyId:
    process.env.AWS_ACCESS_KEY_ID || fallbackConfig.awsAccessKeyId,
  awsSecretAccessKey:
    process.env.AWS_SECRET_ACCESS_KEY || fallbackConfig.awsSecretAccessKey,
  dbUrl: process.env.DB_URL || fallbackConfig.dbUrl,
  jwtSecret: process.env.JWT_SECRET || fallbackConfig.jwtSecret,
  adminInternalApiKey:
    process.env.ADMIN_INTERNAL_API_KEY || fallbackConfig.adminInternalApiKey,
  canary: process.env.CANARY_SECRET_EXFIL_TEST_2025 || "missing",
};
