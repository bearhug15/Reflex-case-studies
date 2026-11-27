theory testResult_VC112
	imports testResultTheory Requirements
begin
lemma
assumes base_inv:"inv(st0)"
	and st1:"st1=(setVarBool st0 ''inp_2'' inp_2)"
	and st2:"st2=(setVarBool st1 ''inp_1'' inp_1)"
	and st3:"st3=(setVarBool st2 ''inp_0'' inp_0)"
	and st3_state:"getPstate st3 ''Init''=''stop''"
	and st3_state:"getPstate st3 ''Controller''=''isOpened''"
	and st3_condition_137:"(\<not> (getVarBool st3 ''inp_0''))"
	and st3_condition_138:"(ltime st3 ''Controller'' \<ge> 0t9s)"
	and st4:"st4=(setVarBool st3 ''out_0'' False)"
	and st5:"st5=setPstate st4 ''Controller'' ''isClosed''"
	and st5_state:"getPstate st5 ''EntranceController''=''isClosed''"
	and st5_condition_139:"(getVarBool st5 ''inp_2'')"
	and st6:"st6=(setVarBool st5 ''out_2'' True)"
	and st7:"st7=setPstate st6 ''EntranceController'' ''isOpened''"
	and st7_state:"getPstate st7 ''Unlocker''=''unlock''"
	and st7_condition_140:"(ltime st7 ''Unlocker'' \<ge> 0t1s)"
	and st8:"st8=(setVarBool st7 ''out_1'' False)"
	and st9:"st9=setPstate st8 ''Unlocker'' ''stop''"
	and st10:"st10=toEnv st9"
	and st_final:"st_final=st10"
shows "inv(st_final)"
end