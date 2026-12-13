# lang-toolkit

여러 언어와 백엔드 프레임워크로 작업할 때 쓰는 스택(stack) 플러그인이다. 스킬 50개(Java·C++·C#/.NET·F#·Go·Kotlin·Perl·Python·Rust·TypeScript·Bun, Spring Boot·JPA·MyBatis·Django·FastAPI·Laravel·NestJS·Prisma·Quarkus·Rails·Ktor·tinystruct, Godot)와 언어별 리뷰어·빌드 해결 에이전트 21개, Java 규칙 원본(`rules-payload/java/`)을 담는다. 설치해 두면 review 플러그인의 `review:review-changes`가 이 언어들의 변경을 언어별 리뷰어에게 보낸다.

```
claude plugin install lang-toolkit@act
```

- allinone에 포함된다. allinone을 설치했다면 따로 설치하지 않아도 되고, 이 플러그인만 쓰려면 `claude plugin install lang-toolkit@act`로 설치한다.
- Java·Spring Boot 요소(스킬 `java-coding-standards`, `jpa-patterns`, `mybatis-patterns`, `springboot-patterns`, `springboot-security`, `springboot-tdd`, `springboot-verification`, 에이전트 `java-reviewer`, `java-build-resolver`, `java-pro`)와 `typescript-reviewer`는 dev-toolkit에서 옮겨 왔다. 이전 이름 `dev-toolkit:<이름>`은 `lang-toolkit:<이름>`으로 바뀐다. 옮겨 온 요소 표는 아래 "옮겨 온 요소"에 있다.
- review 플러그인의 `review:review-changes`와 sdlc 리뷰 단계는 Java 변경을 `lang-toolkit:java-reviewer`에 보낸다. lang-toolkit이 없으면 그 변경은 범용 리뷰로 처리된다.
- 규칙 원본 `rules-payload/java/`는 플러그인으로 배포되지 않는다. lang-toolkit을 user 범위로 설치한 뒤 `core:setup`을 실행하면 `<설정 폴더>/rules/lang-toolkit/`으로 복사된다. 자세한 내용은 [rules-payload/README.md](rules-payload/README.md).
- 스킬은 별도 하네스(커맨드·에이전트·훅·메모리) 없이 단독으로 동작해야 하며, `python scripts/check_skills.py --plugin lang-toolkit` 결과가 ERROR 0이어야 한다.
- 포함된 제3자 자료의 라이선스 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), 항목별 변경 기록은 [ATTRIBUTION.md](ATTRIBUTION.md)에 있다.

## 구성

<!-- inventory:begin -->
### 스킬 (50)

| 스킬 | 설명 |
|---|---|
| `bun-runtime` | Bun as runtime, package manager, bundler, and test runner. |
| `cpp-coding-standards` | C++ coding standards based on the C++ Core Guidelines (isocpp.github.io). |
| `cpp-testing` | Use only when writing/updating/fixing C++ tests, configuring GoogleTest/CTest, diagnosing failing or flaky tests, or adding coverage/sanitizers. |
| `csharp-testing` | C# and .NET testing patterns with xUnit, FluentAssertions, mocking, integration tests, and test organization best practices. |
| `django-celery` | Django + Celery async task patterns — configuration, task design, beat scheduling, retries, canvas workflows, monitoring, and testing. |
| `django-patterns` | Django architecture patterns, REST API design with DRF, ORM best practices, caching, signals, middleware, and production-grade Django apps. |
| `django-security` | Django security best practices, authentication, authorization, CSRF protection, SQL injection prevention, XSS prevention, and secure deployment confi… |
| `django-tdd` | Django testing strategies with pytest-django, TDD methodology, factory_boy, mocking, coverage, and testing Django REST Framework APIs. |
| `django-verification` | Run the full Django verification loop — environment check, mypy/ruff/black linting, migration safety, pytest coverage, pip-audit and bandit scans, se… |
| `dotnet-patterns` | Idiomatic C# and .NET patterns, conventions, dependency injection, async/await, and best practices for building robust, maintainable .NET application… |
| `fastapi-patterns` | FastAPI best practices covering project structure, Pydantic v2 schemas, dependency injection, async handlers, auth, transactional service layers, and… |
| `fsharp-testing` | F# testing patterns with xUnit, FsUnit, Unquote, FsCheck property-based testing, integration tests, and test organization best practices. |
| `generating-python-installer` | Commercial-grade Python installer expert for Windows: Nuitka extreme compilation, dist slimming, DLL footprint analysis, and Inno Setup packaging for… |
| `godot-patterns` | Idiomatic Godot 4 GDScript patterns - static typing, scene and node design, signals, resources, autoloads, input, and lifecycle safety. |
| `godot-testing` | Testing Godot 4 GDScript projects - a zero-dependency headless check scene, gdUnit4 and GUT suites, scene-runner tests, signal assertions, and CI com… |
| `golang-patterns` | Idiomatic Go patterns, best practices, and conventions for building robust, efficient, and maintainable Go applications. |
| `golang-testing` | Go testing patterns including table-driven tests, subtests, benchmarks, fuzzing, and test coverage. |
| `java-coding-standards` | Java coding standards for Spring Boot and Quarkus services: naming, immutability, Optional usage, streams, exceptions, generics, CDI, reactive patter… |
| `jpa-patterns` | JPA/Hibernate patterns for entity design, relationships, query optimization, transactions, auditing, indexing, pagination, and pooling in Spring Boot. |
| `kotlin-exposed-patterns` | JetBrains Exposed ORM patterns including DSL queries, DAO pattern, transactions, HikariCP connection pooling, Flyway migrations, and repository patte… |
| `kotlin-ktor-patterns` | Ktor server patterns including routing DSL, plugins, authentication, Koin DI, kotlinx.serialization, WebSockets, and testApplication testing. |
| `kotlin-patterns` | Idiomatic Kotlin patterns, best practices, and conventions for building robust, efficient, and maintainable Kotlin applications with coroutines, null… |
| `kotlin-testing` | Kotlin testing patterns with Kotest, MockK, coroutine testing, property-based testing, and Kover coverage. |
| `laravel-patterns` | Laravel architecture patterns, routing/controllers, Eloquent ORM, service layers, queues, events, caching, and API resources for production apps. |
| `laravel-plugin-discovery` | Discover and evaluate Laravel packages via LaraPlugins.io MCP. |
| `laravel-security` | Laravel security best practices — authentication, authorization, Eloquent safety, CSRF, XSS prevention, API security, and secure deployment configura… |
| `laravel-tdd` | Laravel testing strategies with PHPUnit, Pest, model factories, HTTP tests, Sanctum authentication testing, mocking, and coverage. |
| `laravel-verification` | Verification loop for Laravel projects: env checks, linting, static analysis, tests with coverage, security scans, and deployment readiness. |
| `mybatis-patterns` | MyBatis and MyBatis-Spring patterns for mapper design, XML and annotation SQL, result mapping, dynamic SQL safety, transactions, batching, pagination… |
| `nestjs-patterns` | NestJS architecture patterns for modules, controllers, providers, DTO validation, guards, interceptors, config, and production-grade TypeScript backe… |
| `perl-patterns` | Modern Perl 5.36+ idioms, best practices, and conventions for building robust, maintainable Perl applications. |
| `perl-security` | Comprehensive Perl security covering taint mode, input validation, safe process execution, DBI parameterized queries, web security (XSS/SQLi/CSRF), a… |
| `perl-testing` | Perl testing patterns using Test2::V0, Test::More, prove runner, mocking, coverage with Devel::Cover, and TDD methodology. |
| `prisma-patterns` | Prisma ORM patterns for TypeScript backends — schema design, query optimization, transactions, pagination, traps like updateMany counts, $transaction… |
| `python-patterns` | Pythonic idioms, PEP 8 standards, type hints, and best practices for building robust, efficient, and maintainable Python applications. |
| `python-testing` | Python testing strategies using pytest, TDD methodology, fixtures, mocking, parametrization, and coverage requirements. |
| `quarkus-patterns` | Quarkus 3.x LTS architecture patterns with Camel messaging, RESTful API design, CDI services, Panache data access, and async processing for event-dri… |
| `quarkus-security` | Quarkus security: JWT/OIDC auth, @RolesAllowed RBAC, Bean Validation, parameterized Panache queries, BCrypt hashing, CORS, rate limiting, audit loggi… |
| `quarkus-tdd` | Test-driven development for Quarkus 3.x LTS using JUnit 6 (JUnit 5 before 3.31), Mockito, REST Assured, Camel testing, and JaCoCo. |
| `quarkus-verification` | Verification loop for Quarkus projects: build, static analysis (Checkstyle, PMD, SpotBugs), JaCoCo test coverage, OWASP dependency and container scan… |
| `rails-patterns` | Ruby on Rails 7.1+ and 8.x framework patterns — skinny controllers with service, form, and query objects, idiomatic ActiveRecord, background jobs, Vi… |
| `rails-security` | Ruby on Rails 7.1+ and 8.x security practices — production config, authentication, authorization, strong parameters, SQL injection, XSS, CSRF, file u… |
| `rust-patterns` | Idiomatic Rust patterns, ownership, error handling, traits, concurrency, and best practices for building safe, performant applications. |
| `rust-testing` | Rust testing patterns including unit tests, integration tests, async testing, property-based testing, mocking, and coverage. |
| `springboot-patterns` | Spring Boot architecture patterns, REST API design, layered services, data access, caching, async processing, and logging. |
| `springboot-security` | Spring Security best practices for authn/authz, validation, CSRF, secrets, headers, rate limiting, and dependency security in Java Spring Boot servic… |
| `springboot-tdd` | Test-driven development for Spring Boot using JUnit 5, Mockito, MockMvc, Testcontainers, and JaCoCo. |
| `springboot-verification` | Run the Spring Boot verification loop — Maven/Gradle build, SpotBugs/PMD/Checkstyle, unit and Testcontainers tests with JaCoCo, OWASP dependency and … |
| `tinystruct-patterns` | Expert guidance for the tinystruct Java framework — Application classes, @Action routes, bin/dispatcher launchers, HTTP/CLI dual mode, the built-in H… |
| `typescript-patterns` | TypeScript patterns for strict, type-safe, maintainable code — strict compiler config, type design, narrowing, discriminated unions, generics, async … |

### 에이전트 (21)

| 에이전트 | 설명 |
|---|---|
| `lang-toolkit:cpp-build-resolver` | C++ build, CMake, and compilation error resolution specialist. |
| `lang-toolkit:cpp-reviewer` | Expert C++ code reviewer specializing in memory safety, modern C++ idioms, concurrency, and performance. |
| `lang-toolkit:csharp-reviewer` | Expert C# code reviewer specializing in .NET conventions, async patterns, security, nullable reference types, and performance. |
| `lang-toolkit:django-build-resolver` | Django/Python build, migration, and dependency error resolution specialist. |
| `lang-toolkit:django-reviewer` | Expert Django code reviewer specializing in ORM correctness, DRF patterns, migration safety, security misconfigurations, and production-grade Django … |
| `lang-toolkit:fastapi-reviewer` | Reviews FastAPI applications for async correctness, dependency injection, Pydantic schemas, security, OpenAPI quality, testing, and production readin… |
| `lang-toolkit:fsharp-reviewer` | Expert F# code reviewer specializing in functional idioms, type safety, pattern matching, computation expressions, and performance. |
| `lang-toolkit:gdscript-reviewer` | Expert GDScript and Godot 4 code reviewer specializing in static typing, scene and node design, signals, lifecycle safety, resources, and performance. |
| `lang-toolkit:go-build-resolver` | Go build, vet, and compilation error resolution specialist. |
| `lang-toolkit:go-reviewer` | Expert Go code reviewer specializing in idiomatic Go, concurrency patterns, error handling, and performance. |
| `lang-toolkit:java-build-resolver` | Java/Maven/Gradle build, compilation, and dependency error resolution specialist. |
| `lang-toolkit:java-pro` | Master Java 21+ with virtual threads, pattern matching, and Spring Boot 4.x (3.x for existing apps), plus GraalVM, Project Loom, and cloud-native pat… |
| `lang-toolkit:java-reviewer` | Expert Java code reviewer for Spring Boot and Quarkus projects. |
| `lang-toolkit:kotlin-build-resolver` | Kotlin/Gradle build, compilation, and dependency error resolution specialist. |
| `lang-toolkit:kotlin-reviewer` | Kotlin and Android/KMP code reviewer. |
| `lang-toolkit:php-reviewer` | Expert PHP code reviewer specializing in PSR-12 compliance, PHP type system, Eloquent ORM patterns, security, and performance. |
| `lang-toolkit:python-reviewer` | Expert Python code reviewer specializing in PEP 8 compliance, Pythonic idioms, type hints, security, and performance. |
| `lang-toolkit:ruby-reviewer` | Expert Ruby and Rails code reviewer specializing in idiomatic Ruby, Active Record query safety, Rails security defaults, and RSpec/Minitest quality. |
| `lang-toolkit:rust-build-resolver` | Rust build, compilation, and dependency error resolution specialist. |
| `lang-toolkit:rust-reviewer` | Expert Rust code reviewer specializing in ownership, lifetimes, error handling, unsafe usage, and idiomatic patterns. |
| `lang-toolkit:typescript-reviewer` | Expert TypeScript/JavaScript code reviewer specializing in type safety, async correctness, Node/web security, and idiomatic patterns. |
<!-- inventory:end -->

## 옮겨 온 요소

아래 표는 `scripts/gen_taxonomy.py`가 만든다. 손으로 고치지 않는다.

<!-- gen:moved-in -->
| 종류 | 이전 호출명 | 새 호출명 |
|---|---|---|
| skill | `dev-toolkit:java-coding-standards` | `lang-toolkit:java-coding-standards` |
| skill | `dev-toolkit:jpa-patterns` | `lang-toolkit:jpa-patterns` |
| skill | `dev-toolkit:mybatis-patterns` | `lang-toolkit:mybatis-patterns` |
| skill | `dev-toolkit:springboot-patterns` | `lang-toolkit:springboot-patterns` |
| skill | `dev-toolkit:springboot-security` | `lang-toolkit:springboot-security` |
| skill | `dev-toolkit:springboot-tdd` | `lang-toolkit:springboot-tdd` |
| skill | `dev-toolkit:springboot-verification` | `lang-toolkit:springboot-verification` |
| agent | `dev-toolkit:java-build-resolver` | `lang-toolkit:java-build-resolver` |
| agent | `dev-toolkit:java-pro` | `lang-toolkit:java-pro` |
| agent | `dev-toolkit:java-reviewer` | `lang-toolkit:java-reviewer` |
| agent | `dev-toolkit:typescript-reviewer` | `lang-toolkit:typescript-reviewer` |
<!-- /gen:moved-in -->
