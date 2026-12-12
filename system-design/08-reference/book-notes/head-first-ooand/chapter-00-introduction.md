---
module: "System Design / Reference"
topic: "Head First OOA&D"
subtopic: "Introduction: how to use the book"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "ooad"]
status: "unread"
---

# Chapter 0: Introduction

**The point.** The introduction is about method, not content. The book assumes you already write Java and have seen UML boxes, and it wants you to learn design by working through one evolving codebase instead of memorizing definitions. For interview prep the useful reading is: design skill is built by repeatedly changing a system, not by reading about it.

## What to take from it

- Design is learned in loops. Each chapter takes a working program, introduces a change, and shows where the structure bends or breaks. Reproduce that loop yourself: write a small parking lot, then add a new vehicle type and a new pricing rule, and watch which classes you have to edit.
- Prerequisites are modest: basic Java syntax, classes and interfaces, and the ability to read a class diagram. If those are shaky, start with the OOP basics before the analysis chapters.
- The book mixes prose with exercises. Skip the puzzles. The part worth your time is sketching the design on paper before reading the author's version, then diffing the two.

## How I would use it for LLD interviews

The book is the analysis half of a low-level design round: gather requirements, write use cases, extract classes, spot variation, and argue about risk. It says little about concurrency, persistence or scale, so pair it with the handbook lessons below.

| Interview step | Book chapters | Handbook lesson |
|---|---|---|
| Clarify scope | 2, 3 | [problem decomposition](../../../06-lld/00-methodology/01-problem-decomposition.md) |
| Find classes | 4, 5 | [nouns to classes](../../../06-lld/00-methodology/02-nouns-to-classes.md) |
| Draw relationships | 5, 6 | [relationships and UML](../../../06-lld/00-methodology/03-relationships-and-uml.md) |
| Pick patterns, defend choices | 7, 8 | [spotting the pattern](../../../06-lld/00-methodology/05-spotting-the-pattern.md) |

## Where this shows up in the handbook

- Methodology overview: [06-lld/00-methodology](../../../06-lld/00-methodology/README.md)
- OOP refresher: [introduction](../../../06-lld/01-oop-fundamentals/introduction.md)
- Next in this book: [Chapter 1](chapter-01-well-designed-apps-rock.md); index: [README](README.md)
