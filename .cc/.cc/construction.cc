#include "construction.hh"
#include "G4RunManager.hh"
#include "G4SDManager.hh"
#include "G4VisAttributes.hh"

MyDetectorConstruction::MyDetectorConstruction()
    : nCols(100), nRows(100), logicDetector(nullptr)
{
    // /detector/nCols and /detector/nRows become available as UI commands
    fMessenger = new G4GenericMessenger(this, "/detector/", "Detector construction");
    fMessenger->DeclareProperty("nCols", nCols, "Number of columns");
    fMessenger->DeclareProperty("nRows", nRows, "Number of rows");
    fMessenger->DeclareProperty("Cherenkov", isCherenkov, "Toggle Cherenkov setup");
    fMessenger->DeclareProperty("Scintillator", isScintillator, "Toggle Scintillator setup");

    DefineMaterials();   // <-- was never called before -> null worldMat -> segfault

    isCherenkov = false;
    isScintillator = true;
}

MyDetectorConstruction::~MyDetectorConstruction()
{
    delete fMessenger;
}

void MyDetectorConstruction::DefineMaterials()
{
    G4NistManager *nist = G4NistManager::Instance();

    SiO2 = new G4Material("SiO2", 2.201*g/cm3, 2);
    SiO2->AddElement(nist->FindOrBuildElement("Si"), 1);
    SiO2->AddElement(nist->FindOrBuildElement("O"), 2);

    H2O = new G4Material("H2O", 1.000*g/cm3, 2);
    H2O->AddElement(nist->FindOrBuildElement("H"), 2);
    H2O->AddElement(nist->FindOrBuildElement("O"), 1);

    C = nist->FindOrBuildElement("C");

    Aerogel = new G4Material("Aerogel", 0.200*g/cm3, 3);
    Aerogel->AddMaterial(SiO2, 62.5*perCent);
    Aerogel->AddMaterial(H2O, 37.4*perCent);
    Aerogel->AddElement(C, 0.1*perCent);

    worldMat = nist->FindOrBuildMaterial("G4_AIR");

    G4double energy[2] = {1.239841939*eV/0.9, 1.239841939*eV/0.2};
    G4double rindexAerogel[2] = {1.1, 1.1};
    G4double rindexWorld[2]   = {1.0, 1.0};

    G4MaterialPropertiesTable *mptAerogel = new G4MaterialPropertiesTable();
    mptAerogel->AddProperty("RINDEX", energy, rindexAerogel, 2);
    Aerogel->SetMaterialPropertiesTable(mptAerogel);

    G4MaterialPropertiesTable *mptWorld = new G4MaterialPropertiesTable();
    mptWorld->AddProperty("RINDEX", energy, rindexWorld, 2);
    worldMat->SetMaterialPropertiesTable(mptWorld);

    Na = nist->FindOrBuildElement("Na");
    I = nist->FindOrBuildElement("I");
    NaI = new G4Material("NaI", 3.67*g/cm3, 2);
    NaI->AddElement(Na, 1);
    NaI->AddElement(I, 1);


}

void MyDetectorConstruction::ConstructCherenkov()
{

    solidRadiator = new G4Box("solidRadiator", 0.4*m, 0.4*m, 0.01*m);
    logicRadiator = new G4LogicalVolume(solidRadiator, Aerogel, "logicRadiator");

    fScoringVolume = logicRadiator;

    // semi-transparent radiator (vis attributes are lost every time the geometry is rebuilt)
    G4VisAttributes *radVis = new G4VisAttributes(G4Colour(0., 0.6, 1., 0.4));
    radVis->SetForceSolid(true);
    logicRadiator->SetVisAttributes(radVis);

    physRadiator  = new G4PVPlacement(0, G4ThreeVector(0., 0., 0.25*m),
                                      logicRadiator, "physRadiator",
                                      logicWorld, false, 0, true);

    // Detector plane covers the full 1 m x 1 m, divided into nCols x nRows pixels
    G4double pitchX = 1.0*m / nCols;
    G4double pitchY = 1.0*m / nRows;

    solidDetector = new G4Box("solidDetector", pitchX/2, pitchY/2, 0.01*m);
    logicDetector = new G4LogicalVolume(solidDetector, worldMat, "logicDetector");
    // pixels are always drawn (orange wireframe)
    G4VisAttributes *detVis = new G4VisAttributes(G4Colour(1., 0.5, 0.));
    detVis->SetForceWireframe(true);
    logicDetector->SetVisAttributes(detVis);

    for (G4int i = 0; i < nCols; i++)
    {
        for (G4int j = 0; j < nRows; j++)
        {
            physDetector = new G4PVPlacement(
                0,
                G4ThreeVector(-0.5*m + (i + 0.5)*pitchX,
                              -0.5*m + (j + 0.5)*pitchY,
                               0.49*m),
                logicDetector, "physDetector", logicWorld,
                false, j + i*nRows, true);
        }
    }

}

void MyDetectorConstruction::ConstructScintillator()
{
    solidScintillator = new G4Tubs("solidScintillator", 10*cm, 20*cm, 30*cm , 0*deg, 360*deg);
    
    logicScintillator = new G4LogicalVolume(solidScintillator, NaI, "logicalScitillator");

    fScoringVolume = logicScintillator;

    physScintillator = new G4PVPlacement(0, G4ThreeVector(0., 0., 0.), logicScintillator, "physScintillator", logicWorld, false, 0, true);
}

G4VPhysicalVolume *MyDetectorConstruction::Construct()
{
    // Wipe the old geometry so Construct() can be called again after
    // /detector/nCols changes + /run/reinitializeGeometry
    G4GeometryManager::GetInstance()->OpenGeometry();
    G4PhysicalVolumeStore::GetInstance()->Clean();
    G4LogicalVolumeStore::GetInstance()->Clean();
    G4SolidStore::GetInstance()->Clean();

    // Clean() deleted the old volumes: forget the pointers to them, otherwise
    // ConstructSDandField() would use a dangling logicDetector when Cherenkov is off
    logicDetector  = nullptr;
    logicRadiator  = nullptr;
    fScoringVolume = nullptr;

    G4cout << ">>> MyDetectorConstruction::Construct()  isCherenkov=" << isCherenkov
           << "  nCols=" << nCols << "  nRows=" << nRows << G4endl;

    if (nCols < 1) nCols = 1;
    if (nRows < 1) nRows = 1;

    solidWorld = new G4Box("solidWorld", 0.5*m, 0.5*m, 0.5*m);
    logicWorld = new G4LogicalVolume(solidWorld, worldMat, "logicWorld");
    physWorld  = new G4PVPlacement(0, G4ThreeVector(), logicWorld, "physWorld",
                                   0, false, 0, true);

    if(isCherenkov)
        ConstructCherenkov();

    if(isScintillator)
        ConstructScintillator();
   
    return physWorld;
}

void MyDetectorConstruction::ConstructSDandField()
{
    if (!logicDetector) return;
    MySensitiveDetector *sensDet = new MySensitiveDetector("SensitiveDetector");
    logicDetector->SetSensitiveDetector(sensDet);
}
