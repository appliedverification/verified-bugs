(* Prove every goal in a WhyML file using Why3's own library.
   A goal counts as proved only if a prover says Valid, or if a Why3 transformation
   replaces it with goals that are all proved. 
   Usage: check CONFIG FILE list | check CONFIG FILE GOAL SECONDS DEPTH TRANSFORMATIONS *)
open Why3

let () =
  let conf = Whyconf.init_config (Some Sys.argv.(1)) in
  let listing = Sys.argv.(3) = "list" in
  let wanted = if listing then -1 else int_of_string Sys.argv.(3) in
  let seconds = if listing then 0. else float_of_string Sys.argv.(4) in
  let order = if listing then [] else String.split_on_char ',' Sys.argv.(6) in
  let depth = if listing then 0 else int_of_string Sys.argv.(5) in
  let main = Whyconf.get_main conf in
  Whyconf.load_plugins main;
  let env = Env.create_env (Whyconf.loadpath main) in
  let prover name =
    let p = Whyconf.filter_one_prover conf (Whyconf.parse_filter_prover name) in
    name, Whyconf.get_complete_command p ~with_steps:false, Driver.load_driver_for_prover main env p in
  let provers = [prover "Alt-Ergo,2.6.0"; prover "Z3,4.15.0,"] in
  let used = Hashtbl.create 7 in
  let call time task =
    List.exists (fun (name, command, driver) ->
      let limits = { Call_provers.limit_time = time; limit_mem = 2000; limit_steps = 0 } in
      let r = Call_provers.wait_on_call (Driver.prove_task ~command ~config:main ~limits driver task) in
      let ok = r.Call_provers.pr_answer = Call_provers.Valid in
      if ok then Hashtbl.replace used name ();
      ok) provers in
  let transform name task =
    match Trans.apply_transform name env task with
    | [t] when Task.task_equal t task -> None
    | ts -> Some ts
    | exception _ -> None in
  let rec prove depth task =
    call seconds task
    || (depth > 0 && List.exists (fun name ->
          match transform name task with
          | Some ts -> List.for_all (prove (depth-1)) ts
          | None -> false) order) in
  let modules = Env.read_file Pmodule.mlw_language env Sys.argv.(2) |> fst in
  let n = ref 0 in
  Wstdlib.Mstr.iter (fun mname m ->
    List.iter (fun whole ->
      let vc = (Task.task_goal whole).Decl.pr_name.Ident.id_string in
      List.iter (fun task ->
        let mine = !n = wanted in
        incr n;
        if mine then begin
          Hashtbl.reset used;
          let _, expl, _ = Termcode.goal_expl_task ~root:false task in
          let ok = prove depth task in
          let names = Hashtbl.fold (fun k () a -> k :: a) used [] |> List.sort compare in
          Printf.printf "%03d %s %s | %s | %s | %s\n%!" (!n - 1) (if ok then "PROVED" else "FAILED")
            mname vc expl (String.concat " + " names)
        end) (Trans.apply_transform "split_vc" env whole))
      (Task.split_theory m.Pmodule.mod_theory None None)) modules;
  if listing then Printf.printf "%d\n" !n
