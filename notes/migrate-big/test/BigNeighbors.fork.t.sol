// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import {Test, console2} from "forge-std/Test.sol";
import {NftTwinMinterUpgradeable} from "../../../src/upgradeable/NftTwinMinterUpgradeable.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

interface ITwinBN {
    function ownerOf(uint256) external view returns (address);
    function tokenURI(uint256) external view returns (string memory);
    function name() external view returns (string memory);
    function symbol() external view returns (string memory);
    function hasRole(bytes32, address) external view returns (bool);
    function balanceOf(address) external view returns (uint256);
    function setNameAndSymbol(string calldata, string calldata) external;
}

/// Local Base fork only. Broadcasts nothing.
contract BigNeighborsFork is Test {
    address constant PROXY = 0xD59860C069Db06A6b9f180BD0dF33352B0D9e42f;
    address constant OWNER = 0xb19F00e095B1387061d73751C772bbA848D196b1;
    address constant BIG = 0x70023CA63910847a5b945D82c98F2EC5877aA26E;
    address constant LF_ORIGIN = 0x22Fc5BB9810Ef92db35acCea463693331bcD0A8A;
    address constant LF_TWIN = 0x1Ec054906b4A45DeBa936Aa88492D725cb06508e;
    string constant PREFIX = "ipfs://QmQGD4bFtazGHDscNG67VzP2cgu32HDDJtFSTvzAtW6na9/";
    bytes32 constant MINTER_ROLE = keccak256("MINTER_ROLE");
    NftTwinMinterUpgradeable m = NftTwinMinterUpgradeable(payable(PROXY));

    function _batch(uint256 n) internal view returns (address[] memory to, uint256[] memory ids) {
        (to, ids) = abi.decode(vm.envBytes(string.concat("BN_BATCH", vm.toString(n))), (address[], uint256[]));
    }

    function test_upgradePrepareMint() public {
        vm.createSelectFork(vm.envOr("BN_BASE_RPC", string("https://mainnet.base.org")), vm.envUint("BN_FORK_BLOCK"));
        vm.setEvmVersion("prague");
        console2.log("fork block", block.number);
        address oldImpl = address(uint160(uint256(vm.load(PROXY, 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc))));
        console2.log("current impl", oldImpl);
        bytes32 peerBefore = m.peers(30324);
        uint32 eidBefore = m.localEid();
        assertEq(m.owner(), OWNER);
        if (m.collectionOf(BIG) != address(0)) { console2.log("Phase 1 already live on Base: pre-upgrade test skipped"); vm.skip(true); }
        assertEq(m.collectionOf(BIG), address(0));

        // 1) upgrade over the live proxy
        // Deploy the EXACT creation bytecode embedded in the signing page (src-only forge build), not a test-unit recompile.
        bytes memory code = vm.envBytes("BN_IMPL_BYTECODE");
        address implAddr;
        assembly { implAddr := create(0, add(code, 0x20), mload(code)) }
        require(implAddr != address(0) && implAddr.code.length > 0, "impl deploy failed");
        NftTwinMinterUpgradeable impl = NftTwinMinterUpgradeable(payable(implAddr));
        console2.log("impl creation bytes", code.length);
        console2.log("new impl runtime size", address(impl).code.length);
        vm.prank(address(0xBEEF)); vm.expectRevert(); m.upgradeToAndCall(address(impl), "");
        vm.prank(OWNER); m.upgradeToAndCall(address(impl), "");
        assertEq(address(uint160(uint256(vm.load(PROXY, 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc)))), address(impl));
        assertEq(m.owner(), OWNER); assertEq(m.peers(30324), peerBefore); assertEq(m.localEid(), eidBefore);
        assertEq(m.collectionOf(LF_ORIGIN), LF_TWIN); // LIL FOOTS mapping intact
        assertEq(ITwinBN(LF_TWIN).ownerOf(1) != address(0), true);

        // LIL FOOTS ownerMintSnapshot untouched: still rejects id 0
        address[] memory oneTo = new address[](1); oneTo[0] = address(0x1234);
        uint256[] memory oneId = new uint256[](1);
        vm.prank(OWNER); vm.expectRevert(abi.encodeWithSelector(NftTwinMinterUpgradeable.BadSnapshotId.selector, 0)); m.ownerMintSnapshot(oneTo, oneId);

        // 2) create the twin: owner-only
        vm.prank(address(0xBEEF));
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, address(0xBEEF)));
        m.ownerPrepareBigNeighbors();
        vm.prank(OWNER); address twin = m.ownerPrepareBigNeighbors();
        console2.log("twin (fork address)", twin);
        assertTrue(twin != address(0)); assertEq(m.collectionOf(BIG), twin);
        vm.prank(OWNER); assertEq(m.ownerPrepareBigNeighbors(), twin); // idempotent
        ITwinBN T = ITwinBN(twin);
        assertTrue(T.hasRole(bytes32(0), OWNER)); assertTrue(T.hasRole(MINTER_ROLE, PROXY));

        // 3) setNameAndSymbol by OWNER (twin admin); non-admin reverts
        vm.prank(address(0xBEEF)); vm.expectRevert(); T.setNameAndSymbol("x", "y");
        vm.prank(OWNER); T.setNameAndSymbol("Big Neighbors", "$BIG");
        assertEq(T.name(), "Big Neighbors"); assertEq(T.symbol(), "$BIG");

        // 4) mint guards
        uint256[] memory ids4 = new uint256[](4); address[] memory to4 = new address[](4);
        ids4[0] = 0; ids4[1] = 1; ids4[2] = 202; ids4[3] = 403;
        to4[0] = 0xCa89AE48a5C61D13E78236DAA4Ac29EE588ea475; to4[1] = 0x116C04890F8203667Bb934618dbf4BE5B110d3F6;
        to4[2] = 0x5E062FF6aF4cCb537739e4aD89d78F800bA517b6; to4[3] = 0x2df5cF3741e0cEA1afaFB53dF8029a87922BC9A3;
        vm.prank(address(0xBEEF));
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, address(0xBEEF)));
        m.ownerMintBigNeighbors(to4, ids4);
        oneId[0] = 404; vm.prank(OWNER); vm.expectRevert(abi.encodeWithSelector(NftTwinMinterUpgradeable.BadSnapshotId.selector, 404)); m.ownerMintBigNeighbors(oneTo, oneId);
        oneId[0] = 5; oneTo[0] = address(0); vm.prank(OWNER); vm.expectRevert(NftTwinMinterUpgradeable.RecipientZero.selector); m.ownerMintBigNeighbors(oneTo, oneId);
        vm.prank(OWNER); vm.expectRevert(NftTwinMinterUpgradeable.LengthMismatch.selector); m.ownerMintBigNeighbors(to4, new uint256[](0));

        uint256 nb = vm.envOr("BN_NBATCH", uint256(0));
        if (nb == 0) {
            // 5a) sample mint incl. 0 and 403
            vm.prank(OWNER); m.ownerMintBigNeighbors(to4, ids4);
            for (uint256 i; i < 4; i++) {
                assertEq(T.ownerOf(ids4[i]), to4[i]);
                assertEq(T.tokenURI(ids4[i]), string.concat(PREFIX, vm.toString(ids4[i])));
            }
            console2.log("tokenURI(0)", T.tokenURI(0)); console2.log("tokenURI(403)", T.tokenURI(403));
            vm.prank(OWNER); vm.expectRevert(); m.ownerMintBigNeighbors(to4, ids4); // re-mint reverts
        } else {
            // 5b) all prepared batches from the (dry or late) snapshot
            uint256 total; uint256 count;
            for (uint256 n = 1; n <= nb; n++) {
                (address[] memory to, uint256[] memory ids) = _batch(n);
                vm.prank(OWNER);
                uint256 g = gasleft(); m.ownerMintBigNeighbors(to, ids); g = g - gasleft();
                total += g; count += ids.length;
                console2.log("batch", n, ids.length);
                console2.log("  exec gas", g, "per token", g / ids.length);
                assertLt(g, 16_000_000);
                for (uint256 i; i < ids.length; i++) {
                    assertEq(T.ownerOf(ids[i]), to[i]);
                    assertEq(T.tokenURI(ids[i]), string.concat(PREFIX, vm.toString(ids[i])));
                }
            }
            assertEq(count, 404);
            console2.log("tokens", count, "avg exec gas/token", total / count);
            console2.log("tokenURI(0)", T.tokenURI(0)); console2.log("tokenURI(403)", T.tokenURI(403));
            (address[] memory t1, uint256[] memory i1) = _batch(1);
            vm.prank(OWNER); vm.expectRevert(); m.ownerMintBigNeighbors(t1, i1); // re-mint reverts
        }
    }

    /// After MC signed Phase 1 on mainnet: no upgrade/prepare here. Checks live state, then mints every prepared batch on the fork.
    function test_postPhase1Mint() public {
        vm.createSelectFork(vm.envOr("BN_BASE_RPC", string("https://mainnet.base.org")), vm.envUint("BN_FORK_BLOCK"));
        vm.setEvmVersion("prague");
        address twin = m.collectionOf(BIG);
        if (twin == address(0)) { console2.log("Phase 1 not live yet: post-Phase-1 test skipped"); vm.skip(true); }
        console2.log("fork block", block.number);
        console2.log("live impl", address(uint160(uint256(vm.load(PROXY, 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc)))));
        assertEq(twin, 0x831c2C40A2C450c2C7e4266e1BD4Ed21BcF00BC5);
        ITwinBN T = ITwinBN(twin);
        assertEq(m.owner(), OWNER); assertEq(T.name(), "Big Neighbors"); assertEq(T.symbol(), "$BIG");
        assertTrue(T.hasRole(bytes32(0), OWNER)); assertTrue(T.hasRole(MINTER_ROLE, PROXY));
        address[] memory oneTo = new address[](1); oneTo[0] = address(0x1234);
        uint256[] memory oneId = new uint256[](1); oneId[0] = 404;
        vm.prank(OWNER); vm.expectRevert(abi.encodeWithSelector(NftTwinMinterUpgradeable.BadSnapshotId.selector, 404)); m.ownerMintBigNeighbors(oneTo, oneId);
        oneId[0] = 0;
        vm.prank(address(0xBEEF));
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, address(0xBEEF)));
        m.ownerMintBigNeighbors(oneTo, oneId);
        uint256 nb = vm.envOr("BN_NBATCH", uint256(0));
        require(nb > 0, "no batches prepared");
        uint256 total; uint256 count;
        for (uint256 n = 1; n <= nb; n++) {
            (address[] memory to, uint256[] memory ids) = _batch(n);
            vm.prank(OWNER);
            uint256 g = gasleft(); m.ownerMintBigNeighbors(to, ids); g = g - gasleft();
            total += g; count += ids.length;
            console2.log("batch", n, ids.length);
            console2.log("  exec gas", g, "per token", g / ids.length);
            assertLt(g, 16_000_000);
            for (uint256 i; i < ids.length; i++) {
                assertEq(T.ownerOf(ids[i]), to[i]);
                assertEq(T.tokenURI(ids[i]), string.concat(PREFIX, vm.toString(ids[i])));
            }
        }
        assertEq(count, 404);
        console2.log("tokens", count, "avg exec gas/token", total / count);
        (address[] memory t1, uint256[] memory i1) = _batch(1);
        vm.prank(OWNER); vm.expectRevert(); m.ownerMintBigNeighbors(t1, i1);
    }
}
