theory testResult_VC15
	imports testResultTheory Requirements
begin
lemma
assumes base_inv:"inv(st0)"
	and st1:"st1=(setVarBool st0 ''inp_3'' inp_3)"
	and st2:"st2=(setVarBool st1 ''inp_2'' inp_2)"
	and st3:"st3=(setVarBool st2 ''inp_1'' inp_1)"
	and st4:"st4=(setVarBool st3 ''inp_0'' inp_0)"
	and st5:"st5=(setVarBool st4 ''inp_4'' inp_4)"
	and st5_state:"getPstate st5 ''Ctrl''=''goDown''"
	and st5_condition_25:"(\<not> (getVarBool st5 ''inp_3''))"
	and st5_condition_29:"(\<not> (getVarBool st5 ''inp_4''))"
	and st5_condition_33:"(\<not> ((getVarBool st5 ''inp_0'') \<or> (getVarBool st5 ''inp_1'')))"
	and st5_condition_35:"(ltime st5 ''Ctrl'' < 120000)"
	and st6:"st6=toEnv st5"
	and st_final:"st_final=st6"
shows "inv(st_final)"
end