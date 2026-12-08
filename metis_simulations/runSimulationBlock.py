#!/usr/bin/env python

from . import setupSimulations as ss
from . import makeCalibPrototypes as mcp

def runSimulationBlock(yamlFiles, params, args):

    """runs a sequence of yaml files with a set of command line parameters"""

    allDarks = []
    allFlats = []
    
    # parse any command line overrides

    simulationSet = ss.setupSimulations()
    extraParams = simulationSet.parseCommandLine(args)
    simulationSet.params = params
    simulationSet.params['nCores'] = int(simulationSet.params['nCores'])

    if simulationSet.params.get('progID') is None:
        simulationSet.params['progID'] = 'SIMULATION'
            
    # override parameters with input
    for elem in extraParams:
        if(extraParams[elem] is not None):
            simulationSet.params[elem] = extraParams[elem]

    # load the YAML files, rename duplicate keys  and then combine into a single dictionary
    
    allrcps = {}
    ii = 0
    redo = {}
    for yamlFile in yamlFiles:
        rcp = simulationSet.loadInput(yamlFile)
        for key in rcp.keys():
            print("GG",key)
            if(key in allrcps.keys()):
                newkey = f"{key}_{ii}"
                redo[key] = newkey
                print("HH",key,newkey)
                ii += 1
        for key in redo:
            
            rcp[redo[key]] = rcp.pop(key)

        allrcps = allrcps | rcp
        
    simulationSet.allrcps = allrcps

    if simulationSet.params.get('testRun') and simulationSet.params.get('writeYaml'):
        return

    # get the start date
    simulationSet.getStartDate()

    # run the simulations
    simulationSet.runSimulations()

    #if not params['testRun']:
    #    simulationSet.updateHeaders()

    # keep track of the date for the next template
    params['startMJD'] = simulationSet.endDate.strftime('%Y-%m-%d %H:%M:%S')

    # and a running tally of the parameters for darks and flats
        
    if(params['doCalib'] > 0):
        simulationSet.calculateCalibs()
        allDarks = allDarks + simulationSet.darkParms
        allFlats = allFlats + simulationSet.flatParms

        
    if params.get('testRun') and params.get('writeYaml'):
        return

    # now do all the calibrations

    if(yamlFiles != []):
        
        allDarks = list(set(allDarks))
        allFlats = list(set(allFlats))
    
        simulationSet.allFileNames = []
        simulationSet.allmjd = []

        simulationSet.calculateDarks(allDarks)
        simulationSet.calculateFlats(allFlats,"skyFlat")
        simulationSet.calculateFlats(allFlats,"lampFlat")

    if(params['doStatic'] == True):
        mcp.generateStaticCalibs(params['outputDir'])

if __name__ == "__main__":
    import sys

    simulationSet = ss.setupSimulations()
    params = simulationSet.parseCommandLine(sys.argv[1:])

    if params['inputFile'] is None:
        sys.exit("error: -i/--inputFile is required")
    if params['outputDir'] is None:
        sys.exit("error: -o/--outputDir is required")

    for key, default in (('small', False), ('doStatic', False),
                         ('doCalib', 0), ('testRun', False), ('nCores', 1),
                         ('writeYaml', False), ('noPsf', False)):
        if params[key] is None:
            params[key] = default

    runSimulationBlock([params['inputFile']], params, sys.argv[1:])
