theory testResult_VC87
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
	and st3_condition_82:"(ltime st3 ''Controller'' \<ge> 0t1s)"
	and st3_condition_96:"(\<not> (getVarBool st3 ''_passed''))"
	and st4:"st4=setPstate st3 ''Controller'' ''isOpened''"
	and st4_state:"getPstate st4 ''EntranceController''=''isOpened''"
	and st4_condition_106:"(\<not> (\<not> (getVarBool st4 ''inp_2'')))"
	and st4_state:"getPstate st4 ''Unlocker''=''unlock''"
	and st4_condition_107:"(ltime st4 ''Unlocker'' \<ge> 0t1s)"
	and st5:"st5=(setVarBool st4 ''out_1'' False)"
	and st6:"st6=setPstate st5 ''Unlocker'' ''stop''"
	and st7:"st7=toEnv st6"
	and st_final:"st_final=st7"
shows "inv(st_final)"
end