const express = require('express');
const validate = require('../middleware/validate');
const { createInspectionSchema } = require('../validators/inspectionValidator');
const inspectionController = require('../controllers/inspectionController');

const router = express.Router();

router.route('/')
  .get(inspectionController.listInspections)
  .post(validate(createInspectionSchema), inspectionController.createInspection);

module.exports = router;
