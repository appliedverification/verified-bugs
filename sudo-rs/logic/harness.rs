// The functions between the markers are copied unchanged from sudo-rs by run.py.
// Everything else here (small types, the reference and the search) is ours.
#![allow(dead_code)]
use std::collections::{HashMap, HashSet};
use std::path::PathBuf;

#[derive(Clone, PartialEq, Debug)]
enum Qualified<T> { Allow(T), Forbid(T) }
#[derive(Clone, PartialEq, Debug)]
enum Meta<T> { All, Only(T), Alias(String) }
type Spec<T> = Qualified<Meta<T>>;
type SpecList<T> = Vec<Spec<T>>;
struct Def<T>(String, SpecList<T>);
struct Error { source: Option<PathBuf>, location: Option<()>, message: String }

//EXTRACTED

// Reference: replace each alias by its definition, flipping signs under "!". The last match wins.
// None means the definitions are outside the proof's assumptions.
fn expand(list: &[Spec<bool>], neg: bool, defs: &[Def<bool>], path: &mut Vec<String>, out: &mut Vec<(bool, bool)>) -> Option<()> {
    for item in list {
        let (sign, who) = match item { Qualified::Allow(w) => (!neg, w), Qualified::Forbid(w) => (neg, w) };
        match who {
            Meta::All => out.push((sign, true)),
            Meta::Only(m) => out.push((sign, *m)),
            Meta::Alias(id) => {
                if path.contains(id) { return None; }
                if let Some(Def(_, body)) = defs.iter().find(|d| d.0 == *id) {
                    path.push(id.clone());
                    expand(body, !sign, defs, path, out)?;
                    path.pop();
                }
            }
        }
    }
    Some(())
}
fn reference(query: &[Spec<bool>], defs: &[Def<bool>]) -> Option<bool> {
    let mut out = vec![];
    expand(query, false, defs, &mut vec![], &mut out)?;
    Some(out.iter().rev().find(|x| x.1).is_some_and(|x| x.0))
}
fn prepare(defs: Vec<Def<bool>>) -> (VecOrd<Def<bool>>, Vec<String>) {
    let mut errors = vec![];
    let order = sanitize_alias_table(&defs, &mut errors);
    (VecOrd(order, defs), errors.into_iter().map(|e| e.message).collect())
}
fn allowed(query: &[Spec<bool>], found: &FoundAliases) -> bool {
    find_item(query, &|m: &bool| *m, found).is_some()
}
fn main() {
    // Only(true) is an entry that matches the person asking; Only(false) is one that does not.
    let mut items = vec![];
    for who in [Meta::All, Meta::Only(true), Meta::Only(false), Meta::Alias("A".into()), Meta::Alias("B".into())] {
        items.push(Qualified::Allow(who.clone()));
        items.push(Qualified::Forbid(who));
    }
    let mut lists: Vec<SpecList<bool>> = vec![vec![]];
    for x in &items { lists.push(vec![x.clone()]); }
    for x in &items { for y in &items { lists.push(vec![x.clone(), y.clone()]); } }

    let (mut cases, mut wrong) = (0u64, 0u64);
    for a in &lists { for b in &lists {
        let (table, messages) = prepare(vec![Def("A".into(), a.clone()), Def("B".into(), b.clone())]);
        if !messages.is_empty() { continue; } // outside the proof's assumptions
        let found = get_aliases(&table, &|m: &bool| *m);
        for q in &lists {
            cases += 1;
            if allowed(q, &found) != reference(q, &table.1).expect("definitions should be well formed") { wrong += 1; }
        }
    } }
    println!("{cases} cases, {wrong} disagree with full expansion");
}
