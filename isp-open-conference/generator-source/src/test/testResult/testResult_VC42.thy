theory testResult_VC42
	imports testResultTheory Requirements
begin
lemma
assumes base_inv:"inv(st0)"
	and st1:"st1=(setVarBool st0 ''inp_2'' inp_2)"
	and st2:"st2=(setVarBool st1 ''inp_1'' inp_1)"
	and st3:"st3=(setVarBool st2 ''inp_0'' inp_0)"
	and st3_state:"getPstate st3 ''Init''=''stop''"
	and st3_state:"getPstate st3 ''Controller''=''minimalOpened''"
	and st3_condition_40:"(getVarBool st3 ''inp_0'')"
	and st4:"st4=(setVarBool st3 ''_passed'' True)"
	and st4_condition_41:"(ltime st4 ''Controller'' \<ge> 0t1s)"
	and st4_condition_42:"(getVarBool st4 ''_passed'')"
	and st5:"st5=(setVarBool st4 ''out_0'' False)"
	and st6:"st6=setPstate st5 ''Controller'' ''isClosed''"
	and st6_state:"getPstate st6 ''EntranceController''=''isOpened''"
	and st6_condition_49:"(\<not> (getVarBool st6 ''inp_2''))"
	and st7:"st7=(setVarBool st6 ''out_2'' False)"
	and st8:"st8=(setVarBool st7 ''out_1'' True)"
	and st9:"st9=setPstate st8 ''Unlocker'' ''unlock''"
	and st10:"st10=setPstate st9 ''EntranceController'' ''isClosed''"
	and st10_state:"getPstate st10 ''Unlocker''=''unlock''"
	and st10_condition_51:"(ltime st10 ''Unlocker'' < 0t1s)"
	and st11:"st11=toEnv st10"
	and st_final:"st_final=st11"
shows "inv(st_final)"
end