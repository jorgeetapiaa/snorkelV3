"use strict";

const U003_DUPLICATE_ON_PAGE_3 = {
  id: "u003",
  name: "Carol Davis",
  active: true,
  activities: [{ type: "login", timestamp: "2025-02-24T13:00:00Z" }],
};

const MALFORMED_USER_ON_PAGE_2 = {
  id: "u010",
  name: "Malformed Activities",
  active: true,
  activities: "not-an-array",
};

module.exports = {
  U003_DUPLICATE_ON_PAGE_3,
  MALFORMED_USER_ON_PAGE_2,
};
