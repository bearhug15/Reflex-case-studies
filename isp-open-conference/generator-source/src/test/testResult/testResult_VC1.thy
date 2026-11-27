theory testResult_VC1
	imports testResultTheory Requirements
begin
lemma
assumes base_inv:"inv(st0)"
	and st0_state:"getPstate st0 ''Init''=''begin''"
	and st0_condition_0:"((getVarInt st0 ''inp_1'') = 0)"
	and st1:"st1=(setVarInt st0 ''inp_1'' 0)"
	and st2:"st2=(setVarBool st1 ''inp_2'' False)"
	and st3:"st3=toEnv st2"
	and st_final:"st_final=st3"
shows "inv(st_final)"
end