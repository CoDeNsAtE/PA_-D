;; Probe exact pin names, coordinates, and CDF parameters of analogLib components
let((cells info)
  cells = '("res" "cap" "ind" "vcvs" "port" "gnd" "vsource")
  info = foreach(mapcar c cells
    let((cv pins cdf pnames)
      cv = dbOpenCellViewByType("analogLib" c "symbol" nil "r")
      pins = if(cv
        foreach(mapcar term cv~>terminals
          list(term~>name car(term~>pins)~>fig~>bBox)
        )
        nil
      )
      when(cv dbClose(cv))
      cdf = cdfGetBaseCellCDF(ddGetObj("analogLib" c))
      pnames = if(cdf foreach(mapcar p cdf~>parameters p~>name) nil)
      list(c pins pnames)
    )
  )
  let((fp)
    fp = outfile("/tmp/pa_ngd_analoglib_info.txt" "w")
    foreach(item info
      fprintf(fp "CELL: %s\n  PINS: %L\n  PARAMS: %L\n" car(item) cadr(item) caddr(item))
    )
    close(fp)
  )
  'PROBE_OK
)
