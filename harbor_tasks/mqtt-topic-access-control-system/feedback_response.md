# 피드백에 대한 반대 의견

## 1. 로그 포맷 명시성에 대한 반대 의견

### 주장: "Tests expect log format '[VALIDATE_CONNECT]' but instructions only specify '[OPERATION]' as an example"

**반대 의견:**

instruction.md의 **TCP Protocol (Port 1884)** 섹션(44-46번째 줄)에서 다음과 같이 명시적으로 정의되어 있습니다:

- `0x01` VALIDATE_CONNECT
- `0x02` VALIDATE_PUBLISH
- `0x03` VALIDATE_SUBSCRIBE

로그 포맷 섹션(30번째 줄, 138번째 줄)에서 `[OPERATION]`이라고 표현한 것은 placeholder이며, 실제로는 위 TCP Protocol 섹션에서 정의된 세 가지 operation 중 하나가 사용되어야 한다는 것이 **명확히 추론 가능**합니다.

또한, instruction.md의 **Logging** 섹션(136-146번째 줄)에서:

- Reason values에 `user_exists` / `user_not_found` (CONNECT), `write_permission` / `no_write_permission` (PUBLISH), `read_permission` / `no_read_permission` (SUBSCRIBE)가 명시되어 있어, 각 operation 타입별로 다른 reason이 사용됨을 보여줍니다. 이는 로그에 operation 타입이 구분되어야 함을 암시합니다.

따라서 `[OPERATION]`이 `VALIDATE_CONNECT`, `VALIDATE_PUBLISH`, `VALIDATE_SUBSCRIBE` 중 하나여야 한다는 것은 **명시적으로 기술되어 있지 않더라도, 문서 전체 맥락에서 충분히 명확**합니다.

---

## 2. TCP ACL_UPDATE 구현 요구사항에 대한 반대 의견

### 주장: "Tests expect TCP ACL_UPDATE operations to succeed but instructions don't specify the implementation requirements"

**반대 의견:**

instruction.md의 **TCP Protocol** 섹션에서 ACL_UPDATE는 다음과 같이 **명확히 명시**되어 있습니다:

**47번째 줄:**

```
- `0x04` ACL_UPDATE: `[update_type (1 byte)] [json_data]` → Response: `[0x84] [0x01] [0x00=success|0x01=error]`
```

**49-57번째 줄: ACL_UPDATE Types (0x04)**
8가지 update type (0x01-0x08)에 대한 상세한 명세가 제공됩니다:

- `0x01`: Add permission
- `0x02`: Remove permission
- `0x03`: Add user
- `0x04`: Remove user
- `0x05`: Add group
- `0x06`: Remove group
- `0x07`: Add user to group
- `0x08`: Remove user from group

각 타입에 대한 JSON 스키마, 동작 방식, 에러 조건이 모두 명시되어 있습니다.

또한, **HTTP API (Port 8080)** 섹션(61-85번째 줄)에서 동일한 기능들이 HTTP로도 제공되며, 이는 TCP ACL_UPDATE와 동일한 비즈니스 로직을 구현해야 함을 보여줍니다. HTTP API의 명세가 상세하므로, 이를 TCP 프로토콜로 변환하여 구현하면 됩니다.

**Error Handling** 섹션(148번째 줄)에서도:

```
- TCP ACL_UPDATE errors: return `[0x84] [0x01] [0x01]`
```

라고 명시되어 있어, 에러 처리 방법까지 제공됩니다.

따라서 TCP ACL_UPDATE의 구현 요구사항은 **충분히 명시되어 있으며**, 구현 가능한 수준의 명세입니다.

---

## 3. 테스트 스위트 포괄성에 대한 반대 의견

### 주장: "This test suite is far too comprehensive. There's no realistic way to review and track down which tests are failing and why."

**반대 의견:**

현재 테스트 스위트는 다음과 같은 구조로 **체계적으로 조직화**되어 있습니다:

1. **기본 기능 테스트** (test_validate_connect_allowed, test_validate_publish_allowed 등)
2. **와일드카드 매칭 테스트** (test_wildcard_matching_single_level, test_wildcard_matching_multi_level)
3. **HTTP API 테스트** (test*http_api*\*)
4. **TCP ACL_UPDATE 테스트** (test*acl_update_tcp*\*)
5. **에러 조건 테스트** (test_acl_update_tcp_remove_nonexistent_user 등)
6. **로그 검증 테스트** (test*log*\*)
7. **성능 및 동시성 테스트** (test_concurrent_requests, test_thread_safety_concurrent_updates)

각 테스트 함수는 **명확한 이름과 docstring**을 가지고 있어, 실패한 테스트를 쉽게 식별할 수 있습니다. 예를 들어:

- `test_log_reason_user_not_found` - 로그에 user_not_found reason이 포함되는지 검증
- `test_acl_update_tcp_add_existing_user` - 기존 사용자 추가 시 에러 반환 검증

또한, pytest를 사용하면 실패한 테스트의 이름과 에러 메시지가 명확히 출력되므로, 리뷰어가 어떤 테스트가 실패했는지 쉽게 파악할 수 있습니다.

테스트가 포괄적인 것은 **MQTT ACL 시스템의 복잡성**을 고려할 때 적절합니다:

- 3가지 validation operation (CONNECT, PUBLISH, SUBSCRIBE)
- 8가지 ACL_UPDATE operation (TCP)
- 8가지 HTTP API endpoint
- 와일드카드 매칭 로직
- 그룹 기반 권한 상속
- 동시성 처리
- 로그 포맷 검증

이러한 복잡한 시스템을 검증하기 위해서는 **포괄적인 테스트 커버리지가 필수**입니다.

---

## 결론

1. **로그 포맷**: TCP Protocol 섹션에서 operation 이름이 명시되어 있어, `[OPERATION]`의 의미가 명확히 추론 가능합니다.

2. **TCP ACL_UPDATE**: 47-57번째 줄에 상세한 명세가 제공되어 있으며, HTTP API 명세와 함께 구현 가능한 수준입니다.

3. **테스트 스위트**: 각 테스트가 명확한 이름과 목적을 가지고 있어, 실패 추적이 가능하며, 시스템의 복잡성을 고려할 때 적절한 수준의 커버리지를 제공합니다.

따라서, 제기된 피드백은 **문서의 명세가 불충분하다는 주장보다는, 문서를 전체적으로 읽고 맥락을 파악해야 한다는 점**을 강조하는 것으로 보입니다. instruction.md는 기술 명세서로서, 각 섹션을 연관지어 읽으면 충분히 구현 가능한 수준의 정보를 제공하고 있습니다.
