theory Barrier_VC_9e6256fe4f7d
	imports BarrierTheory LoopInvariants Requirements
begin
(* STATUS proved fp=17a8477856aea1f0 file=3c2cf56fa3dfcc12 constants=solver req_0=solver req_1=solver req_2=solver req_3=solver req_4=solver req_5=solver req_6=solver req_Opening_opening_0=solver req_Opening_open_0=solver req_Opening_closing_0=solver extra_states_CarController=solver extra_states_Opening=solver *)
(* Proved by cvc5 in 0 ms, every part by the stage "recorded: definitions".
   The query of each part is smt/Barrier_VC_9e6256fe4f7d.part<k>.smt2.
   The proof is the solver's, against the SMT-LIB transcription of the theory, not
   Isabelle's: no proof is given here. *)
(* GENERATED key=VC|S:CarController.waitingForCarPassing/IF:abe3b1=T/S:Opening.open/IF:03e780=F/TO=T keyhash=9e6256fe4f7d6d6f fp=17a8477856aea1f08c7a460cf63ae60af39b8c2e8fa38e8e8867176bceca6026 *)
(* DEFS fixed=af8d75076d4725c7 everywhere=e3b0c44298fc1c14 constants=32cc9e2e30847a8e extra_states_CarController=c32ec9d555e24661 extra_states_Opening=a1393806fad04e21 inv=b1cc2f996dd1b57f ltime=6e5a5c0824e93de9 ltime_mult=ef35c9aaa5b33baa req_0=2f62a1da761aa07b req_1=a37ee3c5cf220a2a req_2=5a03a7e591453ac7 req_3=ea7b49b5e98f8d4c req_4=8e70cfb2402ef7ad req_5=91c9b6956cf9990d req_6=8a676d1226a3d793 req_Opening_closing_0=bcc67d4a423ad952 req_Opening_open_0=9ce199ce4765e26f req_Opening_opening_0=cb260f3a6c4d4e66 *)
context
fixes st0 st1 st2 st3 st4 st5 st6 st_final st7 st8 st9 st10 st11 st12 inp_0 inp_1 inp_2 inp_3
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
	and st6_state:"getPstate st6 ''Opening''=''open''"
	and st6_condition_1:"(\<not> (theBool (getVarVal st6 ''inp_1'' [])))"
	and st6_timeout_2:"(ltime st6 ''Opening'' \<ge> (theNat (getVarVal st_final ''#open_time'' [])))"
	and st7:"st7=(setVarVal st6 ''out_1'' [] (ValBool True))"
	and st8:"st8=(setVarVal st7 ''out_2'' [] (ValBool False))"
	and st9:"st9=(setVarVal st8 ''out_3'' [] (ValBool True))"
	and st10:"st10=setPstate st9 ''Opening'' ''closing''"
	and st11:"st11=reset st10 ''Opening''"
	and st12:"st12=toEnv st11"
	and st_final:"st_final=st12"
begin

lemmas assms = base_constants base_req_0 base_req_1 base_req_2 base_req_3 base_req_4 base_req_5 base_req_6 base_req_Opening_opening_0 base_req_Opening_open_0 base_req_Opening_closing_0 base_extra_states_CarController base_extra_states_Opening st0_boundary st1 st2 st3 st4 st4_state st4_condition_0 st5 st6 st6_state st6_condition_1 st6_timeout_2 st7 st8 st9 st10 st11 st12 st_final

(* Every name the condition speaks of is fixed: one that is not would be read as
   quantified inside its own assumption, which would then say something else. *)
ML_val \<open>
  if exists (fn th => Term.exists_subterm (fn t => Term.is_Var t orelse
      (case t of Const ("Pure.all", _) => true | _ => false)) (Thm.prop_of th)) @{thms assms}
  then error "an assumption of the condition has a name the context does not fix"
  else ()
\<close>

(* PART constants sfp=3ed64c79c13e7787 *)
lemma part_constants: "constants st_final"
(* PROOF-BEGIN constants *)
  sorry
(* PROOF-END constants *)

(* PART req_0 sfp=9d65bd9e25c726a7 *)
lemma part_req_0: "req_0 st_final"
(* PROOF-BEGIN req_0 *)
  sorry
(* PROOF-END req_0 *)

(* PART req_1 sfp=9e3f33e7564b14af *)
lemma part_req_1: "req_1 st_final"
(* PROOF-BEGIN req_1 *)
  sorry
(* PROOF-END req_1 *)

(* PART req_2 sfp=4fc974ebd22cdb05 *)
lemma part_req_2: "req_2 st_final"
(* PROOF-BEGIN req_2 *)
  sorry
(* PROOF-END req_2 *)

(* PART req_3 sfp=ffc09757f1a293ee *)
lemma part_req_3: "req_3 st_final"
(* PROOF-BEGIN req_3 *)
  sorry
(* PROOF-END req_3 *)

(* PART req_4 sfp=26186050e12ee4ed *)
lemma part_req_4: "req_4 st_final"
(* PROOF-BEGIN req_4 *)
  sorry
(* PROOF-END req_4 *)

(* PART req_5 sfp=d4c568aae733aaf3 *)
lemma part_req_5: "req_5 st_final"
(* PROOF-BEGIN req_5 *)
  sorry
(* PROOF-END req_5 *)

(* PART req_6 sfp=8e94b191c1b3f171 *)
lemma part_req_6: "req_6 st_final"
(* PROOF-BEGIN req_6 *)
  sorry
(* PROOF-END req_6 *)

(* PART req_Opening_opening_0 sfp=f94a99722dc75dea *)
lemma part_req_Opening_opening_0: "req_Opening_opening_0 st_final"
(* PROOF-BEGIN req_Opening_opening_0 *)
  sorry
(* PROOF-END req_Opening_opening_0 *)

(* PART req_Opening_open_0 sfp=b774ac97a4f788c0 *)
lemma part_req_Opening_open_0: "req_Opening_open_0 st_final"
(* PROOF-BEGIN req_Opening_open_0 *)
  sorry
(* PROOF-END req_Opening_open_0 *)

(* PART req_Opening_closing_0 sfp=5fc3d97f88a78bfa *)
lemma part_req_Opening_closing_0: "req_Opening_closing_0 st_final"
(* PROOF-BEGIN req_Opening_closing_0 *)
  sorry
(* PROOF-END req_Opening_closing_0 *)

(* PART extra_states_CarController sfp=4b3928e5631e95e4 *)
lemma part_extra_states_CarController: "extra_states_CarController st_final"
(* PROOF-BEGIN extra_states_CarController *)
  sorry
(* PROOF-END extra_states_CarController *)

(* PART extra_states_Opening sfp=44670618347e769c *)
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