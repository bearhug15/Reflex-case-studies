theory testResult_VC96
	imports testResultTheory Requirements
begin
lemma
assumes base_inv:"inv(st0)"
	and st1:"st1=(setVarBool st0 ''inp_2'' inp_2)"
	and st2:"st2=(setVarBool st1 ''inp_1'' inp_1)"
	and st3:"st3=(setVarBool st2 ''inp_0'' inp_0)"
	and st3_state:"getPstate st3 ''Init''=''stop''"
	and st3_state:"getPstate st3 ''Controller''=''minimalOpened''"
	and st3_condition_81:"(\<not> (getVarBool st3 ''inp_0''))"
	and st3_condition_109:"(ltime st3 ''Controller'' < 0t1s)"
	and st3_state:"getPstate st3 ''EntranceController''=''isOpened''"
	and st3_condition_116:"(\<not> (getVarBool st3 ''inp_2''))"
	and st4:"st4=(setVarBool st3 ''out_2'' False)"
	and st5:"st5=(setVarBool st4 ''out_1'' True)"
	and st6:"st6=setPstate st5 ''Unlocker'' ''unlock''"
	and st7:"st7=setPstate st6 ''EntranceController'' ''isClosed''"
	and st7_state:"getPstate st7 ''Unlocker''=''unlock''"
	and st7_condition_117:"(ltime st7 ''Unlocker'' \<ge> 0t1s)"
	and st8:"st8=(setVarBool st7 ''out_1'' False)"
	and st9:"st9=setPstate st8 ''Unlocker'' ''stop''"
	and st10:"st10=toEnv st9"
	and st_final:"st_final=st10"
shows "inv(st_final)"
end