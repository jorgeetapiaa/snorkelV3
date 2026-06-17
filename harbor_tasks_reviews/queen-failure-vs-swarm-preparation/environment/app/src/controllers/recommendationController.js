const asyncHandler = require('../utils/asyncHandler');
const recommendationService = require('../services/recommendationService');

const previewRecommendations = asyncHandler(async (req, res) => {
  const recommendations = await recommendationService.previewRecommendations(req.query);
  res.json({ data: recommendations });
});

module.exports = { previewRecommendations };
