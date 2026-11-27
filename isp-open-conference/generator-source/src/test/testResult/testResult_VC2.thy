theory testResult_VC2
	imports testResultTheory Requirements
begin
lemma
assumes base_inv:"inv(st0)"
	and st0_state:"getPstate st0 ''Init''=''begin''"
	and st0_condition_1:"((getVarInt st0 ''inp_1'') \<noteq> 0) \<and> ((getVarInt st0 ''inp_1'') = 1)"
	and st1:"st1=(setVarBool st0 ''inp_2'' False)"
	and st2:"st2=toEnv st1"
	and st_final:"st_final=st2"
shows "inv(st_final)"
end