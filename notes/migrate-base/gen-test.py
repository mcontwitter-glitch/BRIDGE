import os
here=os.path.dirname(os.path.abspath(__file__))
lits=[]
for n in (1,2,3):
  cd=open(f'{here}/batches/batch-{n:02d}.calldata').read().strip()
  lits.append('hex"'+cd[10:]+'"')
src='''// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import {Test, console2} from "forge-std/Test.sol";
import {NftTwinMinterUpgradeable} from "../../../src/upgradeable/NftTwinMinterUpgradeable.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

interface ITwinView { function ownerOf(uint256) external view returns (address); function tokenURI(uint256) external view returns (string memory); }

/// Local Base fork only. Broadcasts nothing.
contract OwnerMintSnapshotFork is Test {
    address constant PROXY = 0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f;
    address constant TWIN = 0x1Ec054906b4A45DeBa936Aa88492D725cb06508e;
    address constant OWNER = 0xb19F00e095B1387061d73751C772bbA848D196b1;
    address constant ORIGIN = 0x22Fc5BB9810Ef92db35acCea463693331bcD0A8A;
    string constant PREFIX = "ipfs://QmeY3guj7YMSDLbByqhU7ESDCXSsXenJtUAaxKKtkerChd/";
    NftTwinMinterUpgradeable m = NftTwinMinterUpgradeable(payable(PROXY));

    function _batch(uint256 n) internal view returns (address[] memory to, uint256[] memory ids) {
        bytes memory b = vm.envBytes(string.concat("MB_BATCH", vm.toString(n)));
        (to, ids) = abi.decode(b, (address[], uint256[]));
    }

    function test_upgradeAndMint() public {
        vm.createSelectFork(vm.envOr("MB_BASE_RPC", string("https://mainnet.base.org")), vm.envUint("MB_FORK_BLOCK"));
        vm.setEvmVersion("prague"); // Base runs Prague/7702; recipients with 7702 delegates need it
        console2.log("fork block", block.number);
        bytes32 peerBefore = m.peers(30324);
        uint32 eidBefore = m.localEid();
        NftTwinMinterUpgradeable impl = new NftTwinMinterUpgradeable();
        console2.log("impl runtime size", address(impl).code.length);
        vm.prank(address(0xBEEF));
        vm.expectRevert();
        m.upgradeToAndCall(address(impl), "");
        vm.prank(OWNER);
        m.upgradeToAndCall(address(impl), "");
        assertEq(address(uint160(uint256(vm.load(PROXY, 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc)))), address(impl));
        assertEq(m.owner(), OWNER); assertEq(m.peers(30324), peerBefore); assertEq(m.localEid(), eidBefore);
        assertEq(m.collectionOf(ORIGIN), TWIN);

        (address[] memory to1, uint256[] memory ids1) = _batch(1);
        // non-owner reverts
        vm.prank(address(0xBEEF));
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, address(0xBEEF)));
        m.ownerMintSnapshot(to1, ids1);
        // bad inputs
        address[] memory oneTo = new address[](1); oneTo[0] = to1[0];
        uint256[] memory oneId = new uint256[](1);
        oneId[0] = 0; vm.prank(OWNER); vm.expectRevert(abi.encodeWithSelector(NftTwinMinterUpgradeable.BadSnapshotId.selector, 0)); m.ownerMintSnapshot(oneTo, oneId);
        oneId[0] = 4405; vm.prank(OWNER); vm.expectRevert(abi.encodeWithSelector(NftTwinMinterUpgradeable.BadSnapshotId.selector, 4405)); m.ownerMintSnapshot(oneTo, oneId);
        oneId[0] = 215; vm.prank(OWNER); vm.expectRevert(); m.ownerMintSnapshot(oneTo, oneId); // vault twin already on Base
        vm.prank(OWNER); vm.expectRevert(NftTwinMinterUpgradeable.LengthMismatch.selector); m.ownerMintSnapshot(oneTo, new uint256[](0));

        uint256 total; uint256 count;
        uint256 nb = vm.envOr("MB_NBATCH", uint256(3));
        for (uint256 n = 1; n <= nb; n++) {
            (address[] memory to, uint256[] memory ids) = _batch(n);
            vm.prank(OWNER);
            uint256 g = gasleft();
            m.ownerMintSnapshot(to, ids);
            g = g - gasleft();
            total += g; count += ids.length;
            console2.log("batch", n, ids.length);
            console2.log("  exec gas", g, "per token", g / ids.length);
            assertLt(g, 16_000_000);
            for (uint256 i; i < ids.length; i++) {
                assertEq(ITwinView(TWIN).ownerOf(ids[i]), to[i]);
                assertEq(ITwinView(TWIN).tokenURI(ids[i]), string.concat(PREFIX, vm.toString(ids[i])));
            }
        }
        console2.log("tokens", count, "avg exec gas/token", total / count);
        // re-mint of an already minted id reverts cleanly, nothing changes
        oneId[0] = ids1[0];
        vm.prank(OWNER); vm.expectRevert(); m.ownerMintSnapshot(oneTo, oneId);
        assertEq(ITwinView(TWIN).ownerOf(ids1[0]), to1[0]);
    }
}
'''
os.makedirs(f'{here}/test',exist_ok=True)
open(f'{here}/test/OwnerMintSnapshot.fork.t.sol','w').write(src)
print('ok')
