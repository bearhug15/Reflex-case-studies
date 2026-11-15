theory Barrier_VC_2f12c96576ba
	imports BarrierTheory LoopInvariants Requirements
begin
(* STATUS proved fp=28c19dc032a9dea1 file=c6443da61ac3c346 constants=solver req_0=solver req_1=solver req_2=solver req_3=solver req_4=solver req_5=solver req_6=solver req_Opening_opening_0=solver req_Opening_open_0=solver req_Opening_closing_0=solver extra_states_CarController=solver extra_states_Opening=solver *)
(* Proved by cvc5 in 0 ms, every part by the stage "recorded: definitions".
   The query of each part is smt/Barrier_VC_2f12c96576ba.part<k>.smt2.
   The proof is the solver's, against the SMT-LIB transcription of the theory, not
   Isabelle's: no proof is given here. *)
(* GENERATED key=VC|S:CarController.waitingForCar/IF:5ac8bd=T/IF:f07b4d=F/S:Opening.open/IF:03e780=T/TO=F keyhash=2f12c96576ba050c fp=28c19dc032a9dea13277198606a41bff8ea78d973170dadfe8cc9a2db105ba30 *)
(* DEFS fixed=af8d75076d4725c7 everywhere=e3b0c44298fc1c14 constants=32cc9e2e30847a8e extra_states_CarController=c32ec9d555e24661 extra_states_Opening=a1393806fad04e21 inv=b1cc2f996dd1b57f ltime=6e5a5c0824e93de9 ltime_mult=ef35c9aaa5b33baa req_0=2f62a1da761aa07b req_1=a37ee3c5cf220a2a req_2=5a03a7e591453ac7 req_3=ea7b49b5e98f8d4c req_4=8e70cfb2402ef7ad req_5=91c9b6956cf9990d req_6=8a676d1226a3d793 req_Opening_closing_0=bcc67d4a423ad952 req_Opening_open_0=9ce199ce4765e26f req_Opening_opening_0=cb260f3a6c4d4e66 *)
context
fixes st0 st1 st2 st3 st4 st5 st6 st7 st_final st8 inp_0 inp_1 inp_2 inp_3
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
	and st4_state:"getPstate st4 ''CarController''=''waitingForCar''"
	and st4_condition_0:"(theBool (getVarVal st4 ''inp_0'' []))"
	and st4_condition_1:"(\<not> (\<not> (theBool (getVarVal st4 ''out_2'' []))))"
	and st5:"st5=setPstate st4 ''CarController'' ''waitingForCarPassing''"
	and st6:"st6=reset st5 ''CarController''"
	and st6_state:"getPstate st6 ''Opening''=''open''"
	and st6_condition_2:"(theBool (getVarVal st6 ''inp_1'' []))"
	and st7:"st7=reset st6 ''Opening''"
	and st7_timeout_3:"(ltime st7 ''Opening'' < (theNat (getVarVal st_final ''#open_time'' [])))"
	and st8:"st8=toEnv st7"
	and st_final:"st_final=st8"
begin

lemmas assms = base_constants base_req_0 base_req_1 base_req_2 base_req_3 base_req_4 base_req_5 base_req_6 base_req_Opening_opening_0 base_req_Opening_open_0 base_req_Opening_closing_0 base_extra_states_CarController base_extra_states_Opening st0_boundary st1 st2 st3 st4 st4_state st4_condition_0 st4_condition_1 st5 st6 st6_state st6_condition_2 st7 st7_timeout_3 st8 st_final

(* Every name the condition speaks of is fixed: one that is not would be read as
   quantified inside its own assumption, which would then say something else. *)
ML_val \<open>
  if exists (fn th => Term.exists_subterm (fn t => Term.is_Var t orelse
      (case t of Const ("Pure.all", _) => true | _ => false)) (Thm.prop_of th)) @{thms assms}
  then error "an assumption of the condition has a name the context does not fix"
  else ()
\<close>

(* PART constants sfp=c7016a611d352329 *)
lemma part_constants: "constants st_final"
(* PROOF-BEGIN constants *)
  sorry
(* PROOF-END constants *)

(* PART req_0 sfp=725e2dac5bf8d925 *)
lemma part_req_0: "req_0 st_final"
(* PROOF-BEGIN req_0 *)
  sorry
(* PROOF-END req_0 *)

(* PART req_1 sfp=aabd021b0e5af9e6 *)
lemma part_req_1: "req_1 st_final"
(* PROOF-BEGIN req_1 *)
  sorry
(* PROOF-END req_1 *)

(* PART req_2 sfp=c14d7f613c5b67ce *)
lemma part_req_2: "req_2 st_final"
(* PROOF-BEGIN req_2 *)
  sorry
(* PROOF-END req_2 *)

(* PART req_3 sfp=bd88206ee0744a65 *)
lemma part_req_3: "req_3 st_final"
(* PROOF-BEGIN req_3 *)
  sorry
(* PROOF-END req_3 *)

(* PART req_4 sfp=556cc946ab8d0042 *)
lemma part_req_4: "req_4 st_final"
(* PROOF-BEGIN req_4 *)
  sorry
(* PROOF-END req_4 *)

(* PART req_5 sfp=80575977e7d143cb *)
lemma part_req_5: "req_5 st_final"
(* PROOF-BEGIN req_5 *)
  sorry
(* PROOF-END req_5 *)

(* PART req_6 sfp=8a9475b5eb82d265 *)
lemma part_req_6: "req_6 st_final"
(* PROOF-BEGIN req_6 *)
  sorry
(* PROOF-END req_6 *)

(* PART req_Opening_opening_0 sfp=fecbf3dcac87e9ae *)
lemma part_req_Opening_opening_0: "req_Opening_opening_0 st_final"
(* PROOF-BEGIN req_Opening_opening_0 *)
  sorry
(* PROOF-END req_Opening_opening_0 *)

(* PART req_Opening_open_0 sfp=ade93d35126d8d2c *)
lemma part_req_Opening_open_0: "req_Opening_open_0 st_final"
(* PROOF-BEGIN req_Opening_open_0 *)
  sorry
(* PROOF-END req_Opening_open_0 *)

(* PART req_Opening_closing_0 sfp=80d7fcda9549a0a5 *)
lemma part_req_Opening_closing_0: "req_Opening_closing_0 st_final"
(* PROOF-BEGIN req_Opening_closing_0 *)
  sorry
(* PROOF-END req_Opening_closing_0 *)

(* PART extra_states_CarController sfp=6bbbb12c456cc875 *)
lemma part_extra_states_CarController: "extra_states_CarController st_final"
(* PROOF-BEGIN extra_states_CarController *)
  sorry
(* PROOF-END extra_states_CarController *)

(* PART extra_states_Opening sfp=1f63a2769e23b536 *)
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