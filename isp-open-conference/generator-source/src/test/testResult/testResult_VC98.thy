theory testResult_VC98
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
	and st3_condition_119:"(\<not> (\<not> (getVarBool st3 ''inp_2'')))"
	and st3_state:"getPstate st3 ''Unlocker''=''unlock''"
	and st3_condition_120:"(ltime st3 ''Unlocker'' \<ge> 0t1s)"
	and st4:"st4=(setVarBool st3 ''out_1'' False)"
	and st5:"st5=setPstate st4 ''Unlocker'' ''stop''"
	and st6:"st6=toEnv st5"
	and st_final:"st_final=st6"
shows "inv(st_final)"
end