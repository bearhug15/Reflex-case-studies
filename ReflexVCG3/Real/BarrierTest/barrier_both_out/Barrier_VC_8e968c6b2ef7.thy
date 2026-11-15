theory Barrier_VC_8e968c6b2ef7
	imports BarrierTheory LoopInvariants Requirements
begin
(* STATUS proved fp=621b70eb8cbe5b36 file=0c6306bc4240d364 constants=solver req_0=solver req_1=solver req_2=solver req_3=solver req_4=solver req_5=solver req_6=solver req_Opening_opening_0=solver req_Opening_open_0=solver req_Opening_closing_0=solver extra_states_CarController=solver extra_states_Opening=solver *)
(* Proved by cvc5 in 0 ms, every part by the stage "recorded: definitions".
   The query of each part is smt/Barrier_VC_8e968c6b2ef7.part<k>.smt2.
   The proof is the solver's, against the SMT-LIB transcription of the theory, not
   Isabelle's: no proof is given here. *)
(* GENERATED key=VC|S:CarController.waitingForCarPassing/IF:abe3b1=T/S:Opening.stop keyhash=8e968c6b2ef7bfa3 fp=621b70eb8cbe5b36456d06d54f541d72331c1878132f99c4620a4631995e2f03 *)
(* DEFS fixed=af8d75076d4725c7 everywhere=e3b0c44298fc1c14 constants=32cc9e2e30847a8e extra_states_CarController=c32ec9d555e24661 extra_states_Opening=a1393806fad04e21 inv=b1cc2f996dd1b57f req_0=2f62a1da761aa07b req_1=a37ee3c5cf220a2a req_2=5a03a7e591453ac7 req_3=ea7b49b5e98f8d4c req_4=8e70cfb2402ef7ad req_5=91c9b6956cf9990d req_6=8a676d1226a3d793 req_Opening_closing_0=bcc67d4a423ad952 req_Opening_open_0=9ce199ce4765e26f req_Opening_opening_0=cb260f3a6c4d4e66 *)
context
fixes st0 st1 st2 st3 st4 st5 st6 st7 st_final inp_0 inp_1 inp_2 inp_3
assumes base_constants:"constants st0"
	and base_req_0:"req_0 st0"
	and base_req_1:"req_1 st0"
	and base_req_2:"req_2 st0"
	and base_req_3:"req_3 st0"
	and base_req_4:"req_4 st0"
	and base_req_5:"req_5 st0"
	and base_req_6:"req_6 st0"
	and base_req_Opening_opening_0:"req_Opening_opening_0 st0"
	and base_req_Opening_open_0:"req_Opening_open_0 st0"
	and base_req_Opening_closing_0:"req_Opening_closing_0 st0"
	and base_extra_states_CarController:"extra_states_CarController st0"
	and base_extra_states_Opening:"extra_states_Opening st0"
	and st0_boundary:"toEnvP st0"
	and st1:"st1=(setVarVal st0 ''inp_0'' [] (ValBool inp_0))"
	and st2:"st2=(setVarVal st1 ''inp_1'' [] (ValBool inp_1))"
	and st3:"st3=(setVarVal st2 ''inp_2'' [] (ValBool inp_2))"
	and st4:"st4=(setVarVal st3 ''inp_3'' [] (ValBool inp_3))"
	and st4_state:"getPstate st4 ''CarController''=''waitingForCarPassing''"
	and st4_condition_0:"(\<not> (theBool (getVarVal st4 ''inp_0'' [])))"
	and st5:"st5=setPstate st4 ''CarController'' ''waitingForCar''"
	and st6:"st6=reset st5 ''CarController''"
	and st6_state:"getPstate st6 ''Opening''=''stop''"
	and st7:"st7=toEnv st6"
	and st_final:"st_final=st7"
begin

lemmas assms = base_constants base_req_0 base_req_1 base_req_2 base_req_3 base_req_4 base_req_5 base_req_6 base_req_Opening_opening_0 base_req_Opening_open_0 base_req_Opening_closing_0 base_extra_states_CarController base_extra_states_Opening st0_boundary st1 st2 st3 st4 st4_state st4_condition_0 st5 st6 st6_state st7 st_final

(* Every name the condition speaks of is fixed: one that is not would be read as
   quantified inside its own assumption, which would then say something else. *)
ML_val \<open>
  if exists (fn th => Term.exists_subterm (fn t => Term.is_Var t orelse
      (case t of Const ("Pure.all", _) => true | _ => false)) (Thm.prop_of th)) @{thms assms}
  then error "an assumption of the condition has a name the context does not fix"
  else ()
\<close>

(* PART constants sfp=3f7ec3a451b4fc95 *)
lemma part_constants: "constants st_final"
(* PROOF-BEGIN constants *)
  sorry
(* PROOF-END constants *)

(* PART req_0 sfp=0a228c9852787db6 *)
lemma part_req_0: "req_0 st_final"
(* PROOF-BEGIN req_0 *)
  sorry
(* PROOF-END req_0 *)

(* PART req_1 sfp=05c1f6bb3f0c9272 *)
lemma part_req_1: "req_1 st_final"
(* PROOF-BEGIN req_1 *)
  sorry
(* PROOF-END req_1 *)

(* PART req_2 sfp=e6182ed7f2667f3c *)
lemma part_req_2: "req_2 st_final"
(* PROOF-BEGIN req_2 *)
  sorry
(* PROOF-END req_2 *)

(* PART req_3 sfp=8edfd80c669045c8 *)
lemma part_req_3: "req_3 st_final"
(* PROOF-BEGIN req_3 *)
  sorry
(* PROOF-END req_3 *)

(* PART req_4 sfp=b9e859c223a93d8c *)
lemma part_req_4: "req_4 st_final"
(* PROOF-BEGIN req_4 *)
  sorry
(* PROOF-END req_4 *)

(* PART req_5 sfp=7174821d3cdfbd54 *)
lemma part_req_5: "req_5 st_final"
(* PROOF-BEGIN req_5 *)
  sorry
(* PROOF-END req_5 *)

(* PART req_6 sfp=c7f72b3490423d7f *)
lemma part_req_6: "req_6 st_final"
(* PROOF-BEGIN req_6 *)
  sorry
(* PROOF-END req_6 *)

(* PART req_Opening_opening_0 sfp=9d881a7594e8ce85 *)
lemma part_req_Opening_opening_0: "req_Opening_opening_0 st_final"
(* PROOF-BEGIN req_Opening_opening_0 *)
  sorry
(* PROOF-END req_Opening_opening_0 *)

(* PART req_Opening_open_0 sfp=4b2a71fc5085bb7a *)
lemma part_req_Opening_open_0: "req_Opening_open_0 st_final"
(* PROOF-BEGIN req_Opening_open_0 *)
  sorry
(* PROOF-END req_Opening_open_0 *)

(* PART req_Opening_closing_0 sfp=c609b18f21e0db9e *)
lemma part_req_Opening_closing_0: "req_Opening_closing_0 st_final"
(* PROOF-BEGIN req_Opening_closing_0 *)
  sorry
(* PROOF-END req_Opening_closing_0 *)

(* PART extra_states_CarController sfp=edeee9b3fa79fbd5 *)
lemma part_extra_states_CarController: "extra_states_CarController st_final"
(* PROOF-BEGIN extra_states_CarController *)
  sorry
(* PROOF-END extra_states_CarController *)

(* PART extra_states_Opening sfp=9c8b48704cc2f672 *)
lemma part_extra_states_Opening: "extra_states_Opening st_final"
(* PROOF-BEGIN extra_states_Opening *)
  sorry
(* PROOF-END extra_states_Opening *)

lemma condition: "inv(st_final)"
  unfolding inv_def
  using part_constants part_req_0 part_req_1 part_req_2 part_req_3 part_req_4 part_req_5 part_req_6 part_req_Opening_opening_0 part_req_Opening_open_0 part_req_Opening_closing_0 part_extra_states_CarController part_extra_states_Opening
  by ((intro conjI; assumption) | blast)

end
end