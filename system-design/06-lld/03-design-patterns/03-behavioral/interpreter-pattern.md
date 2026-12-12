---
module: "System Design / Low-Level Design"
topic: "Interpreter Pattern"
subtopic: "Representing a small grammar as an AST of expression objects; Interpreter vs parser generators"
prerequisites: ["../02-structural/composite-pattern.md", "../../02-solid-principles/02-open-closed.md"]
difficulty: "advanced"
tags: ["lld", "design-patterns", "behavioral", "interpreter", "ast", "dsl", "java"]
status: "unread"
---

# Interpreter Pattern

```mermaid
classDiagram
    class Expression {
        <<interface>>
        +interpret(Map context) Object
    }
    class Literal {
        -Object value
        +interpret(Map context) Object
    }
    class Variable {
        -String name
        +interpret(Map context) Object
    }
    class GreaterThan {
        -Expression left
        -Expression right
        +interpret(Map context) Object
    }
    class Equals {
        -Expression left
        -Expression right
        +interpret(Map context) Object
    }
    class And {
        -Expression left
        -Expression right
        +interpret(Map context) Object
    }
    Expression <|.. Literal
    Expression <|.. Variable
    Expression <|.. GreaterThan
    Expression <|.. Equals
    Expression <|.. And
    GreaterThan o-- Expression : "left & right"
    Equals o-- Expression : "left & right"
    And o-- Expression : "left & right"
```

## 1. The Problem & Intuition

You are building a rules engine where product managers define filters like `age > 18 AND country == "US"` and evaluate them across millions of user records. Hardcoding the rule in application code requires a deploy for every filter change. The quick dynamic fix is a monolithic recursive evaluator switching on operator strings inside untyped maps:

```java
Object evaluate(Map<String, Object> expr, Map<String, Object> context) {
    String op = (String) expr.get("op");
    if (op.equals("num")) return expr.get("value");
    if (op.equals("var")) return context.get(expr.get("name"));
    if (op.equals("gt"))  return (int) evaluate(left(expr), context) > (int) evaluate(right(expr), context);
    if (op.equals("and")) return (boolean) evaluate(left(expr), context) && (boolean) evaluate(right(expr), context);
    // every new operator (OR, IN, CONTAINS) edits this mega-function
    throw new IllegalArgumentException("Unknown op: " + op);
}
```

Four things break as the DSL grows. Adding a new operator (`OR`, `IN`, `<=`) edits the central `evaluate` method, violating the Open/Closed Principle. The grammar is implicit in ad-hoc map keys rather than an explicit object model. You cannot unit-test `And` or `GreaterThan` without invoking the whole switch. And if you later need to pretty-print, type-check, or compile the rule to SQL, you must write another giant parallel switch.

The constraint is that **each grammar rule should be an independent class so a parsed sentence forms a reusable Abstract Syntax Tree (AST)**. The **Interpreter** pattern defines a representation for a language's grammar alongside an `interpret(context)` operation over that tree. Mental model: evaluating `3 + 4 * 2`. Multiplication binds tighter than addition, forming a tree `Add(3, Mul(4, 2))`; each node evaluates its children and combines their values upward.

## 2. First-Principles Mechanics

Interpreter structures a grammar as a [Composite](../02-structural/composite-pattern.md) tree with four roles:

| Participant | Role | Example |
|---|---|---|
| **AbstractExpression** | Declares `interpret(context)` | `Expression` |
| **TerminalExpression** | Leaf node with no child expressions | `Literal`, `Variable` |
| **NonTerminalExpression** | Composes child `Expression` nodes for one grammar rule | `GreaterThan`, `Equals`, `And`, `Or` |
| **Context** | Variable bindings / runtime input evaluated against the AST | `Map<String, Object>` (user record) |

Notice what the pattern does **not** cover: tokenizing and parsing raw text (`"age > 18 AND ..."`) into the AST is the job of a separate **parser**. You parse the rule text once into an immutable AST, cache it, and call `rule.interpret(context)` repeatedly across records.

In Java, `java.util.regex.Pattern` and `java.text.Format` are standard-library examples of compiled expression/grammar interpreters (and Spring's SpEL / Google's CEL serve production rule needs). Interpreter is the least-used GoF pattern because **each grammar rule becomes a class**: great for 5-15 stable rules, catastrophic for a full programming language.

### Interpreter versus its neighbours

| Approach / Pattern | Best for | Scaling with grammar size | How operations are added |
|---|---|---|---|
| **Interpreter** | Small, stable DSLs (feature flags, filters, calculators) | Poor ($O(R)$ classes for $R$ rules; class explosion) | New method on AST or pair with [Visitor](visitor-pattern.md) |
| **Parser Generator (ANTLR)** | SQL, config languages, complex evolving grammars | Excellent (declarative `.g4` grammar generates lexer + parser) | Generate AST/listener/visitor from grammar |
| **[Composite](../02-structural/composite-pattern.md)** | Structural part-whole trees without language semantics | Shares identical tree shape | Uniform `operation()` across tree |
| **[Visitor](visitor-pattern.md)** | Adding new tree passes (`eval`, `prettyPrint`, `toSql`) | Keeps AST node classes untouched | One new `Visitor` class |
| **[Strategy](strategy-pattern.md)** | Single flat algorithm swap | Not recursive over grammar rules | One new strategy class |

The senior engineering signal: explicitly call out **ANTLR** (or an embedded expression engine like CEL/SpEL) as soon as the grammar grows beyond simple boolean/arithmetic rules, and pair the AST with [Visitor](visitor-pattern.md) if you need multiple traversals (validate, optimize, print, evaluate).

## 3. Worked Numerical / Trace Example

Consider the parsed AST for `age > 18 AND country == "US"` (`And(GreaterThan(Variable("age"), Literal(18)), Equals(Variable("country"), Literal("US")))`). The AST has **7 nodes** (4 terminals, 3 non-terminals).

| Record | `GreaterThan` result | Short-circuit skips right? | `Equals` result | `And` result | Nodes evaluated |
|---|---|---|---|---|---|
| `{age: 25, country: "US"}` | `25 > 18` -> `true` | No | `"US" == "US"` -> `true` | `true` | 7 / 7 |
| `{age: 15, country: "US"}` | `15 > 18` -> `false` | **Yes** (Java `&&` / Python `and`) | skipped | `false` | 4 / 7 (~43% saved) |
| `{age: 30, country: "IN"}` | `30 > 18` -> `true` | No | `"IN" == "US"` -> `false` | `false` | 7 / 7 |

Evaluating 1,000,000 records against the **cached AST** performs zero string parsing overhead. By contrast, re-parsing the rule string per record at even `5 microseconds` per parse wastes `5 seconds` of pure CPU per million evaluations before evaluating a single predicate.

## 4. Minimal Code / Config / Execution Pattern

Java AST expression evaluator with short-circuit boolean logic:

```java
import java.util.*;

interface Expression {
    Object interpret(Map<String, Object> context);
}

class Literal implements Expression {
    private final Object value;
    Literal(Object value) { this.value = value; }
    public Object interpret(Map<String, Object> context) { return value; }
}

class Variable implements Expression {
    private final String name;
    Variable(String name) { this.name = name; }
    public Object interpret(Map<String, Object> context) {
        if (!context.containsKey(name)) {
            throw new IllegalArgumentException("Missing variable: " + name);
        }
        return context.get(name);
    }
}

class GreaterThan implements Expression {
    private final Expression left, right;
    GreaterThan(Expression left, Expression right) { this.left = left; this.right = right; }
    public Object interpret(Map<String, Object> context) {
        return ((Number) left.interpret(context)).doubleValue()
             > ((Number) right.interpret(context)).doubleValue();
    }
}

class Equals implements Expression {
    private final Expression left, right;
    Equals(Expression left, Expression right) { this.left = left; this.right = right; }
    public Object interpret(Map<String, Object> context) {
        return Objects.equals(left.interpret(context), right.interpret(context));
    }
}

class And implements Expression {
    private final Expression left, right;
    And(Expression left, Expression right) { this.left = left; this.right = right; }
    public Object interpret(Map<String, Object> context) {
        return (boolean) left.interpret(context) && (boolean) right.interpret(context);
    }
}

class Or implements Expression {
    private final Expression left, right;
    Or(Expression left, Expression right) { this.left = left; this.right = right; }
    public Object interpret(Map<String, Object> context) {
        return (boolean) left.interpret(context) || (boolean) right.interpret(context);
    }
}

public class Main {
    public static void main(String[] args) {
        // Parse once -> reuse AST across all records
        Expression rule = new And(
            new GreaterThan(new Variable("age"), new Literal(18)),
            new Equals(new Variable("country"), new Literal("US"))
        );

        System.out.println(rule.interpret(Map.of("age", 25, "country", "US"))); // true
        System.out.println(rule.interpret(Map.of("age", 15, "country", "US"))); // false
        System.out.println(rule.interpret(Map.of("age", 30, "country", "IN"))); // false
    }
}
```

Python equivalent including a tiny postfix/RPN parser so raw rule tokens produce an AST cleanly:

```python
from typing import Any, Protocol


class Expr(Protocol):
    def interpret(self, ctx: dict[str, Any]) -> Any: ...


class Literal:
    def __init__(self, value: Any) -> None:
        self.value = value

    def interpret(self, ctx: dict[str, Any]) -> Any:
        return self.value


class Var:
    def __init__(self, name: str) -> None:
        self.name = name

    def interpret(self, ctx: dict[str, Any]) -> Any:
        if self.name not in ctx:
            raise KeyError(f"Undefined variable: {self.name}")
        return ctx[self.name]


class Gt:
    def __init__(self, left: Expr, right: Expr) -> None:
        self.left, self.right = left, right

    def interpret(self, ctx: dict[str, Any]) -> bool:
        return self.left.interpret(ctx) > self.right.interpret(ctx)


class Eq:
    def __init__(self, left: Expr, right: Expr) -> None:
        self.left, self.right = left, right

    def interpret(self, ctx: dict[str, Any]) -> bool:
        return self.left.interpret(ctx) == self.right.interpret(ctx)


class And:
    def __init__(self, left: Expr, right: Expr) -> None:
        self.left, self.right = left, right

    def interpret(self, ctx: dict[str, Any]) -> bool:
        return bool(self.left.interpret(ctx)) and bool(self.right.interpret(ctx))


def parse_rpn(tokens: list[str]) -> Expr:
    """Builds an AST from postfix tokens: ['age', '18', '>', 'country', '\"US\"', '==', 'AND']."""
    ops = {">": Gt, "==": Eq, "AND": And}
    stack: list[Expr] = []
    for tok in tokens:
        if tok in ops:
            right, left = stack.pop(), stack.pop()
            stack.append(ops[tok](left, right))
        elif tok.isdigit():
            stack.append(Literal(int(tok)))
        elif tok.startswith('"') and tok.endswith('"'):
            stack.append(Literal(tok[1:-1]))
        else:
            stack.append(Var(tok))
    if len(stack) != 1:
        raise ValueError("Malformed expression")
    return stack[0]


ast = parse_rpn(["age", "18", ">", "country", '"US"', "==", "AND"])
print(ast.interpret({"age": 25, "country": "US"}))  # True
print(ast.interpret({"age": 15, "country": "US"}))  # False
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Class explosion** | 40+ tiny expression classes; unreadable codebase | Grammar grew beyond simple predicates | Switch to ANTLR / parser generator or an embedded DSL (CEL, SpEL) |
| **Re-parsing on hot path** | High CPU & GC pressure per request | Calling parser on every record instead of caching AST | Parse once on rule save, cache immutable thread-safe AST |
| **Deep recursion crash** | `StackOverflowError` / `RecursionError` on nested rules | Adversarial or generated expression nested 10,000 levels deep | Enforce `maxDepth` in parser or evaluate with an explicit stack |
| **Runtime type / null errors** | `ClassCastException` or `NullPointerException` during evaluation | Untyped `Object interpret(...)` evaluated against missing fields | Add a static type-check pass (via [Visitor](visitor-pattern.md)) at parse time |
| **Untrusted DSL injection / DoS** | User rules trigger slow regexes or infinite work | Unrestricted operators or regex backtracking | Whitelist operators, bound AST size, avoid `eval()` |

**What breaks first in practice:** teams underestimate grammar growth—what starts as `AND`/`OR`/`>` quickly gains `IN`, `NOT`, parentheses, arithmetic, date functions, and type coercion, turning a hand-rolled Interpreter into a brittle half-compiler.

### When not to use it

Skip Interpreter when the grammar has more than a dozen or so rules, changes often, or needs error recovery and precedence handling: every rule is a class, so the class count grows with the grammar and the hand-rolled parser becomes the real maintenance cost. Reach for ANTLR, a PEG library, or an embedded engine (CEL, SpEL, JsonLogic) instead. Also skip it when the "language" is really a handful of fixed options, where a [Strategy](strategy-pattern.md) per option or a plain `switch` is shorter and easier to test. Interpreter walks a tree to *evaluate* it; if you need several operations over the same tree (eval, validate, print), move those into a [Visitor](visitor-pattern.md).

## 6. Interview Angles

**[Easy] What is the Interpreter pattern and when should you NOT use it?**
It models each grammar rule as a class (terminal leaves and non-terminal composites) so sentences parse into an AST evaluated recursively via `interpret(context)`. Do not use it for complex or rapidly changing grammars—class explosion makes it unmaintainable, and a parser generator like ANTLR or an existing expression engine (CEL, SpEL) is the right tool.
**Cross-questions:** What is the difference between a terminal and non-terminal expression? Does Interpreter cover tokenization/parsing?
**Trap:** Writing `eval()` or a parser inside `interpret()`, mixing parsing concerns with AST evaluation.

**[Medium] How do Interpreter, Composite, and Visitor work together?**
Interpreter's AST *is* a [Composite](../02-structural/composite-pattern.md) tree of expressions. If you put `interpret()`, `prettyPrint()`, and `typeCheck()` directly on every expression class, adding a new tree pass edits every node. Pairing the AST with [Visitor](visitor-pattern.md) lets you add new passes (`EvalVisitor`, `SqlPushdownVisitor`, `TypeCheckVisitor`) as separate classes without touching the AST nodes.
**Cross-questions:** When would you compile the AST to bytecode instead of interpreting recursively? How do you handle operator precedence?
**Trap:** Conflating Composite (any tree structure) with Interpreter (a grammar-driven AST evaluating sentences against a context).

**[Hard] Design a feature-flag / promotion rule engine evaluating 100,000 requests per second with dynamic rules like `(tier == "GOLD" OR spend > 500) AND region IN ["US", "CA"]`.**
Parse rules once at publish time (using ANTLR or a small recursive-descent parser) into a validated, immutable AST; reject malformed types or excessive depth before publishing. Cache compiled ASTs in memory per service instance (versioned by rule ID). Evaluate with short-circuiting (`And`/`Or`), pre-hashed `Set` lookups for `IN` lists, and zero allocations per request. If rules only touch indexed attributes and run over stored datasets, add a `SqlVisitor` or inverted-index compiler to push predicates down rather than scanning records in memory.
**Cross-questions:** How do you validate rules before rollout? How do you debug why a specific user failed a rule? How do you roll back a bad rule?
**Trap:** Parsing JSON/string rules inside the 100k QPS hot path instead of pre-compiling and caching immutable ASTs.

## 7. Takeaways & Connections

- Interpreter represents a small, stable grammar as a Composite AST where terminals are leaves and non-terminals combine sub-expressions.
- Always separate **parsing** (build AST once) from **interpreting** (evaluate cached AST across many contexts).
- Name **ANTLR** (or CEL/SpEL) as the boundary: Interpreter is for tiny DSLs, never full programming languages.
- Pair with [Composite](../02-structural/composite-pattern.md) (tree shape) and [Visitor](visitor-pattern.md) (multiple passes like `eval`, `validate`, `toSql`).
- Sibling behavioral patterns: [Strategy](strategy-pattern.md), [Command](command-pattern.md), [Chain of Responsibility](chain-of-responsibility.md), [State](state-pattern.md), [Observer](observer-pattern.md), [Mediator](mediator-pattern.md), [Iterator](iterator-pattern.md), [Memento](memento-pattern.md), [Template Method](template-method-pattern.md).
- Principles: [Open/Closed](../../02-solid-principles/02-open-closed.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md); framework: [LLD template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Design a Coupon System](../../06-problems/02-frequent-problems/17-design-coupon-system.md), [Design a Search Engine](../../06-problems/04-advanced-niche/27-design-search-engine.md), [Design a Logger Library](../../06-problems/03-domain-specific/19-design-logger-library.md).
- Behavioral overview in the book notes: [Dive into Design Patterns, Behavioral overview](../../../08-reference/book-notes/dive-into-design-patterns/06-behavioral/00-behavioral-overview.md).
