const express = require('express');
const validate = require('../middleware/validate');
const { createHiveSchema } = require('../validators/hiveValidator');
const hiveController = require('../controllers/hiveController');

const router = express.Router();

router.route('/')
  .get(hiveController.listHives)
  .post(validate(createHiveSchema), hiveController.createHive);

module.exports = router;
