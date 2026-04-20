"use strict";

let activitiesRequestCount = 0;
let transientErrorCount = 0;
let page2RequestCount = 0;
let timeoutInjectedCount = 0;
let malformedJsonCount = 0;

function bumpActivitiesRequest() {
  activitiesRequestCount += 1;
}

function bumpPage2() {
  page2RequestCount += 1;
}

function getPage2RequestCount() {
  return page2RequestCount;
}

function bumpTransientError() {
  transientErrorCount += 1;
}

function bumpTimeoutInjected() {
  timeoutInjectedCount += 1;
}

function bumpMalformedJson() {
  malformedJsonCount += 1;
}

function snapshot() {
  return {
    activities_request_count: activitiesRequestCount,
    transient_error_count: transientErrorCount,
    page_2_request_count: page2RequestCount,
    timeout_injected_count: timeoutInjectedCount,
    malformed_json_count: malformedJsonCount,
  };
}

module.exports = {
  bumpActivitiesRequest,
  bumpPage2,
  getPage2RequestCount,
  bumpTransientError,
  bumpTimeoutInjected,
  bumpMalformedJson,
  snapshot,
};
